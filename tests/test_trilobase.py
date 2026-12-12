"""
Tests for Trilobase domain-specific functionality (taxonomy, geography, stratigraphy).
"""

import json
import sqlite3
import os
import sys
import tempfile
import zipfile

import pytest

# Add scripts/ to path for db_path helper
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from db_path import find_trilobita_db, find_paleocore_db

import scoda_engine.scoda_package as scoda_package
from scoda_engine.app import app
from scoda_engine.scoda_package import get_db, ScodaPackage








# --- Declarative Manifest Detail Views (Phase 39) ---

class TestManifestDetailSchema:
    """Tests for manifest detail view schema (Phase 39)."""

    def _get_manifest(self, client):
        response = client.get('/api/manifest')
        return response.json()['manifest']

    def _detail_views(self, client):
        m = self._get_manifest(client)
        return {k: v for k, v in m['views'].items() if v['type'] == 'detail'}

    def _table_views(self, client):
        m = self._get_manifest(client)
        return {k: v for k, v in m['views'].items() if v['type'] == 'table'}

    def test_detail_view_count(self, client):
        """Should have 7 detail views."""
        assert len(self._detail_views(client)) == 7

    def test_detail_views_have_source(self, client):
        """All detail views should have source with {id} placeholder."""
        for key, view in self._detail_views(client).items():
            assert 'source' in view, f"{key} missing source"
            assert '{id}' in view['source'], f"{key} source missing {{id}}"

    def test_detail_views_have_title_template(self, client):
        """All detail views should have title_template."""
        for key, view in self._detail_views(client).items():
            assert 'title_template' in view, f"{key} missing title_template"
            assert 'format' in view['title_template'], f"{key} title_template missing format"

    def test_detail_views_have_sections(self, client):
        """All detail views should have non-empty sections."""
        for key, view in self._detail_views(client).items():
            assert 'sections' in view, f"{key} missing sections"
            assert len(view['sections']) > 0, f"{key} has empty sections"

    def test_detail_sections_have_type(self, client):
        """Every section should have a type field."""
        for key, view in self._detail_views(client).items():
            for i, section in enumerate(view['sections']):
                assert 'type' in section, f"{key} section[{i}] missing type"

    def test_field_grid_sections_have_fields(self, client):
        """field_grid sections should have fields array."""
        for key, view in self._detail_views(client).items():
            for section in view['sections']:
                if section['type'] == 'field_grid':
                    assert 'fields' in section, f"{key} field_grid missing fields"
                    assert len(section['fields']) > 0

    def test_linked_table_sections_have_columns(self, client):
        """linked_table sections should have columns and data_key."""
        for key, view in self._detail_views(client).items():
            for section in view['sections']:
                if section['type'] == 'linked_table':
                    assert 'columns' in section, f"{key} linked_table missing columns"
                    assert 'data_key' in section, f"{key} linked_table missing data_key"

    def test_table_views_have_on_row_click(self, client):
        """All table views should have on_row_click."""
        for key, view in self._table_views(client).items():
            assert 'on_row_click' in view, f"{key} missing on_row_click"
            rc = view['on_row_click']
            assert 'detail_view' in rc, f"{key} on_row_click missing detail_view"
            assert 'id_key' in rc, f"{key} on_row_click missing id_key"

    def test_on_row_click_references_existing_detail(self, client):
        """on_row_click detail_view should reference an existing view."""
        m = self._get_manifest(client)
        for key, view in self._table_views(client).items():
            target = view['on_row_click']['detail_view']
            assert target in m['views'], f"{key} references non-existent view {target}"

    def test_genus_detail_has_all_section_types(self, client):
        """genus_detail should cover multiple section types."""
        m = self._get_manifest(client)
        genus = m['views']['genus_detail']
        types = {s['type'] for s in genus['sections']}
        assert 'field_grid' in types
        assert 'genus_geography' in types
        assert 'annotations' in types

    def test_rank_detail_has_rank_children(self, client):
        """rank_detail should have rank_children section."""
        m = self._get_manifest(client)
        rank = m['views']['rank_detail']
        types = {s['type'] for s in rank['sections']}
        assert 'rank_children' in types
        assert 'rank_statistics' in types

    def test_chronostrat_detail_has_tagged_list(self, client):
        """chronostrat_detail should have tagged_list for mapped codes."""
        m = self._get_manifest(client)
        chrono = m['views'].get('chronostrat_detail')
        if chrono:
            types = {s['type'] for s in chrono['sections']}
            assert 'tagged_list' in types or 'field_grid' in types

    def test_bibliography_detail_has_raw_text(self, client):
        """bibliography_detail should have raw_text section."""
        m = self._get_manifest(client)
        bib = m['views']['bibliography_detail']
        types = {s['type'] for s in bib['sections']}
        assert 'raw_text' in types

    def test_chart_view_has_nested_table_display(self, client):
        """chronostratigraphy_table should have hierarchy type with nested_table_display."""
        m = self._get_manifest(client)
        chrono = m['views']['chronostratigraphy_table']
        assert chrono['type'] == 'hierarchy'
        assert chrono['display'] == 'nested_table'
        assert 'nested_table_display' in chrono
        assert 'cell_click' in chrono['nested_table_display']

    def test_opinions_column_has_label_map(self, client):
        """Opinions related_taxon_name column should have label_map for dynamic header."""
        m = self._get_manifest(client)
        rank_detail = m['views']['rank_detail']
        opinions_section = next(
            s for s in rank_detail['sections'] if s.get('data_key') == 'opinions'
        )
        col = next(c for c in opinions_section['columns'] if c['key'] == 'related_taxon_name')
        assert col['label'] == 'Related Taxon'
        assert 'label_map' in col
        lm = col['label_map']
        assert lm['key'] == 'opinion_type'
        assert lm['map']['PLACED_IN'] == 'Proposed Parent'
        assert lm['map']['SPELLING_OF'] == 'Correct Spelling'
        assert lm['map']['SYNONYM_OF'] == 'Valid Name'


# --- Manifest Hierarchy Options (Phase 41 → A-3 정규화) ---

class TestManifestHierarchy:
    """Tests for manifest hierarchy_options, tree_display, nested_table_display."""

    def _get_manifest(self, client):
        response = client.get('/api/manifest')
        return response.json()['manifest']

    def test_tree_view_has_hierarchy_options(self, client):
        """taxonomy_tree should have hierarchy_options with required keys."""
        m = self._get_manifest(client)
        tree = m['views']['taxonomy_tree']
        assert tree['type'] == 'hierarchy'
        assert tree['display'] == 'tree'
        assert 'hierarchy_options' in tree
        opts = tree['hierarchy_options']
        for key in ['id_key', 'parent_key', 'label_key', 'rank_key']:
            assert key in opts, f"hierarchy_options missing key: {key}"

    def test_tree_display_item_query_exists(self, client):
        """tree_display.item_query should reference an existing named query."""
        m = self._get_manifest(client)
        tree_disp = m['views']['taxonomy_tree']['tree_display']
        assert 'item_query' in tree_disp
        assert 'item_param' in tree_disp

        queries_response = client.get('/api/queries')
        query_names = {q['name'] for q in queries_response.json()}
        assert tree_disp['item_query'] in query_names, \
            f"item_query '{tree_disp['item_query']}' not found in named queries"

    def test_tree_display_item_columns(self, client):
        """tree_display.item_columns should be an array of column definitions."""
        m = self._get_manifest(client)
        tree_disp = m['views']['taxonomy_tree']['tree_display']
        assert 'item_columns' in tree_disp
        cols = tree_disp['item_columns']
        assert isinstance(cols, list)
        assert len(cols) > 0
        for col in cols:
            assert 'key' in col, "Each item_column must have 'key'"
            assert 'label' in col, "Each item_column must have 'label'"

    def test_tree_display_on_node_info(self, client):
        """tree_display.on_node_info should define detail view navigation."""
        m = self._get_manifest(client)
        tree_disp = m['views']['taxonomy_tree']['tree_display']
        assert 'on_node_info' in tree_disp
        info = tree_disp['on_node_info']
        assert 'detail_view' in info
        assert info['detail_view'] in m['views'], \
            f"on_node_info.detail_view '{info['detail_view']}' not in manifest views"

    def test_nested_table_rank_columns(self, client):
        """nested_table_display.rank_columns should be an array with rank and label."""
        m = self._get_manifest(client)
        nt_disp = m['views']['chronostratigraphy_table']['nested_table_display']
        assert 'rank_columns' in nt_disp
        cols = nt_disp['rank_columns']
        assert isinstance(cols, list)
        assert len(cols) >= 4  # At least Eon, Era, Period, Epoch
        for col in cols:
            assert 'rank' in col, "Each rank_column must have 'rank'"
            assert 'label' in col, "Each rank_column must have 'label'"

    def test_nested_table_value_column(self, client):
        """nested_table_display.value_column should exist with key and label."""
        m = self._get_manifest(client)
        nt_disp = m['views']['chronostratigraphy_table']['nested_table_display']
        assert 'value_column' in nt_disp
        vc = nt_disp['value_column']
        assert 'key' in vc
        assert 'label' in vc

    def test_hierarchy_skip_ranks(self, client):
        """hierarchy_options.skip_ranks should be a list."""
        m = self._get_manifest(client)
        opts = m['views']['chronostratigraphy_table']['hierarchy_options']
        assert 'skip_ranks' in opts
        assert isinstance(opts['skip_ranks'], list)

    def test_no_legacy_tree_chart_options(self, client):
        """Views should not have legacy tree_options/chart_options keys."""
        m = self._get_manifest(client)
        tree = m['views']['taxonomy_tree']
        assert 'tree_options' not in tree, "Legacy 'tree_options' should be hierarchy_options + tree_display"
        chrono = m['views']['chronostratigraphy_table']
        assert 'chart_options' not in chrono, "Legacy 'chart_options' should be hierarchy_options + nested_table_display"


# --- Release Mechanism (Phase 16) ---




# --- PaleoCore .scoda Package (Phase 35) ---

class TestPaleocoreScoda:
    """Tests for creating and using paleocore.scoda packages."""

    def _create_paleocore_db(self, tmp_path):
        """Create a minimal paleocore DB for testing."""
        pc_db = str(tmp_path / "pc_test.db")
        conn = sqlite3.connect(pc_db)
        cursor = conn.cursor()
        cursor.executescript("""
            CREATE TABLE artifact_metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            INSERT INTO artifact_metadata (key, value) VALUES ('artifact_id', 'paleocore');
            INSERT INTO artifact_metadata (key, value) VALUES ('name', 'PaleoCore');
            INSERT INTO artifact_metadata (key, value) VALUES ('version', '0.3.0');
            INSERT INTO artifact_metadata (key, value) VALUES ('schema_version', '1.0');
            INSERT INTO artifact_metadata (key, value) VALUES ('description', 'Test PaleoCore');
            INSERT INTO artifact_metadata (key, value) VALUES ('license', 'CC-BY-4.0');

            CREATE TABLE provenance (
                id INTEGER PRIMARY KEY,
                source_type TEXT NOT NULL,
                citation TEXT NOT NULL,
                description TEXT,
                year INTEGER,
                url TEXT
            );

            CREATE TABLE schema_descriptions (
                table_name TEXT NOT NULL,
                column_name TEXT,
                description TEXT NOT NULL,
                PRIMARY KEY (table_name, column_name)
            );

            CREATE TABLE countries (
                id INTEGER PRIMARY KEY,
                name TEXT UNIQUE NOT NULL,
                code TEXT
            );
            INSERT INTO countries VALUES (1, 'Germany', 'DE');
            INSERT INTO countries VALUES (2, 'Sweden', 'SE');

            CREATE TABLE formations (
                id INTEGER PRIMARY KEY,
                name TEXT UNIQUE NOT NULL,
                normalized_name TEXT,
                formation_type TEXT,
                country TEXT,
                period TEXT
            );
            INSERT INTO formations VALUES (1, 'Alum Sh', 'alum sh', 'Sh', 'Sweden', 'Cambrian');
        """)
        conn.commit()
        conn.close()
        return pc_db

    def test_create_paleocore_scoda(self, tmp_path):
        """ScodaPackage.create should work with paleocore DB (no taxonomic_ranks)."""
        pc_db = self._create_paleocore_db(tmp_path)
        scoda_path = str(tmp_path / "test_paleocore.scoda")
        result = ScodaPackage.create(pc_db, scoda_path)
        assert os.path.exists(result)
        assert zipfile.is_zipfile(result)

    def test_paleocore_scoda_manifest(self, tmp_path):
        """PaleoCore .scoda manifest should have correct metadata."""
        pc_db = self._create_paleocore_db(tmp_path)
        scoda_path = str(tmp_path / "test_paleocore.scoda")
        ScodaPackage.create(pc_db, scoda_path)

        with ScodaPackage(scoda_path) as pkg:
            assert pkg.name == 'paleocore'
            assert pkg.version == '0.3.0'
            assert pkg.record_count == 3  # 2 countries + 1 formation
            assert pkg.verify_checksum()

    def test_paleocore_scoda_record_count(self, tmp_path):
        """record_count should sum data tables, excluding SCODA metadata tables."""
        pc_db = self._create_paleocore_db(tmp_path)
        scoda_path = str(tmp_path / "test_paleocore.scoda")
        ScodaPackage.create(pc_db, scoda_path)

        with ScodaPackage(scoda_path) as pkg:
            # countries(2) + formations(1) = 3
            # artifact_metadata, provenance, schema_descriptions excluded
            assert pkg.record_count == 3

    def test_trilobita_scoda_with_dependency(self, test_db, tmp_path):
        """trilobita.scoda can declare dependency on paleocore."""
        canonical_db, _, _ = test_db
        scoda_path = str(tmp_path / "trilobita_dep.scoda")
        dep = {
            "dependencies": [{
                "name": "paleocore",
                "version": "0.3.0",
                "file": "paleocore.scoda",
            }]
        }
        ScodaPackage.create(canonical_db, scoda_path, metadata=dep)

        with ScodaPackage(scoda_path) as pkg:
            assert 'dependencies' in pkg.manifest
            assert len(pkg.manifest['dependencies']) == 1
            assert pkg.manifest['dependencies'][0]['name'] == 'paleocore'

    def test_paleocore_scoda_db_accessible(self, tmp_path):
        """Extracted paleocore DB should be queryable."""
        pc_db = self._create_paleocore_db(tmp_path)
        scoda_path = str(tmp_path / "test_paleocore.scoda")
        ScodaPackage.create(pc_db, scoda_path)

        with ScodaPackage(scoda_path) as pkg:
            conn = sqlite3.connect(pkg.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as cnt FROM countries")
            assert cursor.fetchone()['cnt'] == 2
            cursor.execute("SELECT COUNT(*) as cnt FROM formations")
            assert cursor.fetchone()['cnt'] == 1
            conn.close()


# --- ICS Chronostrat (Phase 28) ---




# --- ICS Chronostrat (Phase 28) ---

class TestICSChronostrat:
    """Tests for ics_chronostrat and temporal_ics_mapping tables (in paleocore.db)."""

    def test_ics_table_exists(self, test_db):
        """ics_chronostrat table should exist with sample data."""
        _, _, paleocore_db = test_db
        conn = sqlite3.connect(paleocore_db)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM ics_chronostrat")
        count = cursor.fetchone()[0]
        conn.close()
        assert count == 6

    def test_ics_hierarchy_eon_to_age(self, test_db):
        """Hierarchy chain: Wuliuan → Miaolingian → Cambrian → Paleozoic → Phanerozoic."""
        _, _, paleocore_db = test_db
        conn = sqlite3.connect(paleocore_db)
        cursor = conn.cursor()
        # Walk up from Wuliuan (Age) to Phanerozoic (Eon)
        cursor.execute("""
            SELECT a.name, e.name, p.name, er.name, eo.name
            FROM ics_chronostrat a
            JOIN ics_chronostrat e ON a.parent_id = e.id
            JOIN ics_chronostrat p ON e.parent_id = p.id
            JOIN ics_chronostrat er ON p.parent_id = er.id
            JOIN ics_chronostrat eo ON er.parent_id = eo.id
            WHERE a.name = 'Wuliuan'
        """)
        row = cursor.fetchone()
        conn.close()
        assert row == ('Wuliuan', 'Miaolingian', 'Cambrian', 'Paleozoic', 'Phanerozoic')

    def test_ics_ranks(self, test_db):
        """Each concept should have a valid rank."""
        _, _, paleocore_db = test_db
        conn = sqlite3.connect(paleocore_db)
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT rank FROM ics_chronostrat ORDER BY rank")
        ranks = {row[0] for row in cursor.fetchall()}
        conn.close()
        assert ranks == {'Age', 'Eon', 'Epoch', 'Era', 'Period'}

    def test_ics_cambrian_time_range(self, test_db):
        """Cambrian should have start_mya=538.8 and end_mya=486.85."""
        _, _, paleocore_db = test_db
        conn = sqlite3.connect(paleocore_db)
        cursor = conn.cursor()
        cursor.execute("SELECT start_mya, end_mya FROM ics_chronostrat WHERE name = 'Cambrian'")
        row = cursor.fetchone()
        conn.close()
        assert row[0] == 538.8
        assert row[1] == 486.85

    def test_ics_color_and_short_code(self, test_db):
        """Cambrian should have color #7FA056 and short code Ep."""
        _, _, paleocore_db = test_db
        conn = sqlite3.connect(paleocore_db)
        cursor = conn.cursor()
        cursor.execute("SELECT color, short_code FROM ics_chronostrat WHERE name = 'Cambrian'")
        row = cursor.fetchone()
        conn.close()
        assert row[0] == '#7FA056'
        assert row[1] == 'Ep'

    def test_ics_unique_uri(self, test_db):
        """Each concept should have a unique URI."""
        _, _, paleocore_db = test_db
        conn = sqlite3.connect(paleocore_db)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(DISTINCT ics_uri) FROM ics_chronostrat")
        distinct = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM ics_chronostrat")
        total = cursor.fetchone()[0]
        conn.close()
        assert distinct == total

    def test_mapping_table_exists(self, test_db):
        """temporal_ics_mapping table should exist with sample data."""
        _, _, paleocore_db = test_db
        conn = sqlite3.connect(paleocore_db)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM temporal_ics_mapping")
        count = cursor.fetchone()[0]
        conn.close()
        assert count == 6

    def test_mapping_exact(self, test_db):
        """MCAM should map exactly to Miaolingian."""
        _, _, paleocore_db = test_db
        conn = sqlite3.connect(paleocore_db)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ic.name, m.mapping_type
            FROM temporal_ics_mapping m
            JOIN ics_chronostrat ic ON m.ics_id = ic.id
            WHERE m.temporal_code = 'MCAM'
        """)
        row = cursor.fetchone()
        conn.close()
        assert row[0] == 'Miaolingian'
        assert row[1] == 'exact'

    def test_mapping_aggregate(self, test_db):
        """MUCAM should map to both Miaolingian and Furongian as aggregate."""
        _, _, paleocore_db = test_db
        conn = sqlite3.connect(paleocore_db)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ic.name, m.mapping_type
            FROM temporal_ics_mapping m
            JOIN ics_chronostrat ic ON m.ics_id = ic.id
            WHERE m.temporal_code = 'MUCAM'
            ORDER BY ic.name
        """)
        rows = cursor.fetchall()
        conn.close()
        assert len(rows) == 2
        assert rows[0] == ('Furongian', 'aggregate')
        assert rows[1] == ('Miaolingian', 'aggregate')




# --- Combined SCODA Deployment (Phase 36) ---




# --- Combined SCODA Deployment (Phase 36) ---

class TestCombinedScodaDeployment:
    """Tests for combined trilobita.scoda + paleocore.scoda deployment."""

    def _add_scoda_metadata_to_paleocore(self, paleocore_db_path):
        """Add SCODA metadata tables to paleocore DB for .scoda packaging."""
        conn = sqlite3.connect(paleocore_db_path)
        cursor = conn.cursor()
        cursor.executescript("""
            CREATE TABLE IF NOT EXISTS artifact_metadata (
                key TEXT PRIMARY KEY, value TEXT NOT NULL
            );
            INSERT OR REPLACE INTO artifact_metadata VALUES ('artifact_id', 'paleocore');
            INSERT OR REPLACE INTO artifact_metadata VALUES ('name', 'PaleoCore');
            INSERT OR REPLACE INTO artifact_metadata VALUES ('version', '0.3.0');
            INSERT OR REPLACE INTO artifact_metadata VALUES ('schema_version', '1.0');
            INSERT OR REPLACE INTO artifact_metadata VALUES ('description', 'Test PaleoCore');
            INSERT OR REPLACE INTO artifact_metadata VALUES ('license', 'CC-BY-4.0');

            CREATE TABLE IF NOT EXISTS provenance (
                id INTEGER PRIMARY KEY, source_type TEXT NOT NULL,
                citation TEXT NOT NULL, description TEXT, year INTEGER, url TEXT
            );

            CREATE TABLE IF NOT EXISTS schema_descriptions (
                table_name TEXT NOT NULL, column_name TEXT,
                description TEXT NOT NULL, PRIMARY KEY (table_name, column_name)
            );
        """)
        conn.commit()
        conn.close()

    def _setup_combined_scoda(self, test_db, tmp_path):
        """Create both .scoda packages from test DBs and set module-level paths."""
        canonical_db, overlay_db, paleocore_db = test_db
        self._add_scoda_metadata_to_paleocore(paleocore_db)

        tri_scoda = str(tmp_path / "trilobita.scoda")
        pc_scoda = str(tmp_path / "paleocore.scoda")
        ScodaPackage.create(canonical_db, tri_scoda)
        ScodaPackage.create(paleocore_db, pc_scoda)

        tri_pkg = ScodaPackage(tri_scoda)
        pc_pkg = ScodaPackage(pc_scoda)

        scoda_package._canonical_db = tri_pkg.db_path
        scoda_package._overlay_db = overlay_db
        scoda_package._dep_dbs = {'pc': pc_pkg.db_path}
        scoda_package._scoda_pkg = tri_pkg
        scoda_package._dep_pkgs = [pc_pkg]

        return tri_pkg, pc_pkg

    def test_combined_scoda_get_db(self, test_db, tmp_path):
        """Two .scoda packages should yield working 3-DB ATTACH + cross-DB JOIN."""
        try:
            self._setup_combined_scoda(test_db, tmp_path)

            conn = get_db()
            dbs = conn.execute("PRAGMA database_list").fetchall()
            db_names = [row['name'] for row in dbs]
            assert 'main' in db_names
            assert 'overlay' in db_names
            assert 'pc' in db_names

            # Cross-DB JOIN: genus_locations ↔ pc.countries
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) as cnt
                FROM genus_locations gl
                JOIN pc.countries c ON gl.country_id = c.id
            """)
            assert cursor.fetchone()['cnt'] > 0
            conn.close()
        finally:
            scoda_package._reset_paths()

    def test_combined_scoda_api(self, test_db, tmp_path):
        """/api/manifest should work with .scoda-extracted DBs."""
        try:
            self._setup_combined_scoda(test_db, tmp_path)

            from starlette.testclient import TestClient
            with TestClient(app) as client:
                response = client.get('/api/manifest')
                assert response.status_code == 200
                data = response.json()
                assert 'manifest' in data
        finally:
            scoda_package._reset_paths()

    def test_combined_scoda_info(self, test_db, tmp_path):
        """get_scoda_info() should report scoda source and dependency databases."""
        try:
            self._setup_combined_scoda(test_db, tmp_path)

            info = scoda_package.get_scoda_info()
            assert info['source_type'] == 'scoda'
            assert info['canonical_exists'] is True
            assert 'pc' in info['dep_dbs']
        finally:
            scoda_package._reset_paths()

    def test_combined_scoda_genus_detail(self, test_db, tmp_path):
        """Composite genus detail should JOIN pc.formations and pc.geographic_regions from .scoda."""
        try:
            self._setup_combined_scoda(test_db, tmp_path)

            from starlette.testclient import TestClient
            with TestClient(app) as client:
                response = client.get('/api/composite/genus_detail?id=101')  # Acuticryphops
                assert response.status_code == 200
                data = response.json()
                assert data['name'] == 'Acuticryphops'
                # formations via pc.formations
                assert len(data['formations']) > 0
                # locations via pc.geographic_regions
                assert len(data['locations']) > 0
        finally:
            scoda_package._reset_paths()



# ---------------------------------------------------------------------------
# Phase 46: Composite endpoint domain-specific validation
# ---------------------------------------------------------------------------


class TestCompositeFormationDetail:
    """Composite formation detail via manifest-driven queries."""

    def test_formation_composite(self, client):
        """Composite formation detail should return formation info + genera."""
        response = client.get('/api/composite/formation_detail?id=1')
        assert response.status_code == 200
        data = response.json()
        assert data['name'] == 'Büdesheimer Sh'
        assert 'genera' in data
        assert isinstance(data['genera'], list)
        assert len(data['genera']) == 1
        assert data['genera'][0]['name'] == 'Acuticryphops'

    def test_formation_not_found(self, client):
        response = client.get('/api/composite/formation_detail?id=9999')
        assert response.status_code == 404


class TestCompositeCountryDetail:
    """Composite country detail via manifest-driven queries."""

    def test_country_composite(self, client):
        """Composite country detail should return country info + regions + genera."""
        response = client.get('/api/composite/country_detail?id=1')
        assert response.status_code == 200
        data = response.json()
        assert data['name'] == 'Germany'
        assert 'regions' in data
        assert 'genera' in data
        assert isinstance(data['regions'], list)
        assert isinstance(data['genera'], list)

    def test_country_has_regions(self, client):
        response = client.get('/api/composite/country_detail?id=1')
        data = response.json()
        region_names = [r['name'] for r in data['regions']]
        assert 'Eifel' in region_names

    def test_country_has_genera(self, client):
        response = client.get('/api/composite/country_detail?id=1')
        data = response.json()
        genus_names = [g['name'] for g in data['genera']]
        assert 'Acuticryphops' in genus_names


class TestCompositeRegionDetail:
    """Composite region detail via manifest-driven queries."""

    def test_region_composite(self, client):
        """Composite region detail should return region info + genera."""
        response = client.get('/api/composite/region_detail?id=3')
        assert response.status_code == 200
        data = response.json()
        assert data['name'] == 'Eifel'
        assert data['country_name'] == 'Germany'
        assert 'genera' in data
        assert len(data['genera']) == 1
        assert data['genera'][0]['name'] == 'Acuticryphops'


class TestCompositeBibliographyDetail:
    """Composite bibliography detail via manifest-driven queries."""

    def test_bibliography_composite(self, client):
        """Composite bibliography detail should return bib info + taxa."""
        response = client.get('/api/composite/bibliography_detail?id=1')
        assert response.status_code == 200
        data = response.json()
        assert data['authors'] == 'Jell, P.A. & Adrain, J.M.'
        assert data['year'] == 2002
        assert 'taxa' in data
        assert isinstance(data['taxa'], list)


class TestCompositeChronostratDetail:
    """Composite chronostrat detail via manifest-driven queries."""

    def test_chronostrat_composite(self, client):
        """Composite chronostrat detail should return unit + children + mappings + genera."""
        response = client.get('/api/composite/chronostrat_detail?id=3')
        assert response.status_code == 200
        data = response.json()
        assert data['name'] == 'Cambrian'
        assert data['rank'] == 'Period'
        assert 'children' in data
        assert 'mappings' in data
        assert 'genera' in data
        assert isinstance(data['children'], list)

    def test_chronostrat_has_children(self, client):
        """Cambrian should have child epochs (Miaolingian, Furongian)."""
        response = client.get('/api/composite/chronostrat_detail?id=3')
        data = response.json()
        child_names = [c['name'] for c in data['children']]
        assert 'Miaolingian' in child_names
        assert 'Furongian' in child_names

    def test_chronostrat_has_mappings(self, client):
        """Cambrian should have temporal code mappings."""
        response = client.get('/api/composite/chronostrat_detail?id=3')
        data = response.json()
        codes = [m['temporal_code'] for m in data['mappings']]
        assert 'CAM' in codes

    def test_chronostrat_genera(self, client):
        """Furongian (id=6) has UCAM mapping → should find Olenus."""
        response = client.get('/api/composite/chronostrat_detail?id=6')
        data = response.json()
        assert data['name'] == 'Furongian'
        genus_names = [g['name'] for g in data['genera']]
        assert 'Olenus' in genus_names


# ---------------------------------------------------------------------------
# PackageRegistry tests
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# B-1: Taxonomic Opinions PoC
# ---------------------------------------------------------------------------

class TestTaxonomicOpinions:
    """Tests for taxonomic_opinions table, triggers, constraints, and API integration."""

    # --- Schema tests ---

    def test_opinions_table_exists(self, test_db):
        """taxonomic_opinions table should exist in the test DB."""
        conn = sqlite3.connect(test_db[0])
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='taxonomic_opinions'")
        assert cursor.fetchone()[0] == 1
        conn.close()

    def test_opinions_columns(self, test_db):
        """taxonomic_opinions should have all expected columns."""
        conn = sqlite3.connect(test_db[0])
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(taxonomic_opinions)")
        columns = {row[1] for row in cursor.fetchall()}
        expected = {
            'id', 'taxon_id', 'opinion_type', 'related_taxon_id', 'proposed_valid',
            'bibliography_id', 'assertion_status', 'curation_confidence',
            'is_accepted', 'synonym_type', 'notes', 'created_at'
        }
        assert expected.issubset(columns)
        conn.close()

    def test_is_placeholder_column(self, test_db):
        """taxonomic_ranks should have is_placeholder column."""
        conn = sqlite3.connect(test_db[0])
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(taxonomic_ranks)")
        columns = {row[1] for row in cursor.fetchall()}
        assert 'is_placeholder' in columns
        conn.close()

    # --- Constraint tests ---

    def test_opinion_type_check(self, test_db):
        """Invalid opinion_type should be rejected by CHECK constraint."""
        conn = sqlite3.connect(test_db[0])
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("""
                INSERT INTO taxonomic_opinions (taxon_id, opinion_type, related_taxon_id)
                VALUES (2, 'INVALID_TYPE', 1)
            """)
        conn.close()

    def test_assertion_status_check(self, test_db):
        """Invalid assertion_status should be rejected."""
        conn = sqlite3.connect(test_db[0])
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("""
                INSERT INTO taxonomic_opinions (taxon_id, opinion_type, related_taxon_id, assertion_status)
                VALUES (2, 'PLACED_IN', 1, 'BOGUS')
            """)
        conn.close()

    def test_curation_confidence_check(self, test_db):
        """Invalid curation_confidence should be rejected."""
        conn = sqlite3.connect(test_db[0])
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("""
                INSERT INTO taxonomic_opinions (taxon_id, opinion_type, related_taxon_id, curation_confidence)
                VALUES (2, 'PLACED_IN', 1, 'BOGUS')
            """)
        conn.close()

    def test_partial_unique_accepted_non_placed(self, test_db):
        """Partial unique index prevents two accepted for same taxon+type (non-PLACED_IN)."""
        conn = sqlite3.connect(test_db[0])
        # Insert first accepted VALID_AS (no trigger for VALID_AS)
        conn.execute("""
            INSERT INTO taxonomic_opinions (taxon_id, opinion_type, proposed_valid, is_accepted)
            VALUES (100, 'VALID_AS', 1, 1)
        """)
        conn.commit()
        # Second accepted VALID_AS for same taxon should fail (unique index, no trigger to deactivate)
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("""
                INSERT INTO taxonomic_opinions (taxon_id, opinion_type, proposed_valid, is_accepted)
                VALUES (100, 'VALID_AS', 0, 1)
            """)
        conn.close()

    # --- Trigger tests ---

    def test_trigger_insert_sync_parent(self, test_db):
        """Inserting accepted PLACED_IN should update parent_id."""
        conn = sqlite3.connect(test_db[0])
        cursor = conn.cursor()
        # Phacopidae (id=10) currently parent_id=2 (Phacopida)
        cursor.execute("SELECT parent_id FROM taxonomic_ranks WHERE id = 10")
        assert cursor.fetchone()[0] == 2

        # Insert accepted PLACED_IN: Phacopidae → Ptychopariida (id=3)
        cursor.execute("""
            INSERT INTO taxonomic_opinions (taxon_id, opinion_type, related_taxon_id, is_accepted)
            VALUES (10, 'PLACED_IN', 3, 1)
        """)
        conn.commit()

        # parent_id should now be 3
        cursor.execute("SELECT parent_id FROM taxonomic_ranks WHERE id = 10")
        assert cursor.fetchone()[0] == 3
        conn.close()

    def test_trigger_update_sync_parent(self, test_db):
        """Updating is_accepted to 1 should update parent_id."""
        conn = sqlite3.connect(test_db[0])
        cursor = conn.cursor()
        # Phacopida (id=2) has accepted opinion pointing to Trilobita (id=1)
        # and alternative pointing to Ptychopariida (id=3)
        cursor.execute("SELECT parent_id FROM taxonomic_ranks WHERE id = 2")
        assert cursor.fetchone()[0] == 1

        # Accept the alternative opinion (id=2: Phacopida → Ptychopariida)
        cursor.execute("UPDATE taxonomic_opinions SET is_accepted = 1 WHERE id = 2")
        conn.commit()

        # parent_id should now be 3 (Ptychopariida)
        cursor.execute("SELECT parent_id FROM taxonomic_ranks WHERE id = 2")
        assert cursor.fetchone()[0] == 3

        # Previous accepted (id=1) should be deactivated
        cursor.execute("SELECT is_accepted FROM taxonomic_opinions WHERE id = 1")
        assert cursor.fetchone()[0] == 0
        conn.close()

    def test_trigger_deactivates_previous(self, test_db):
        """New accepted opinion should deactivate previous accepted."""
        conn = sqlite3.connect(test_db[0])
        cursor = conn.cursor()
        # Insert new accepted PLACED_IN for Phacopida (already has accepted id=1)
        cursor.execute("""
            INSERT INTO taxonomic_opinions (taxon_id, opinion_type, related_taxon_id, is_accepted)
            VALUES (2, 'PLACED_IN', 3, 1)
        """)
        conn.commit()

        # Old opinion (id=1) should now be is_accepted=0
        cursor.execute("SELECT is_accepted FROM taxonomic_opinions WHERE id = 1")
        assert cursor.fetchone()[0] == 0

        # New opinion should be the only accepted
        cursor.execute("""
            SELECT COUNT(*) FROM taxonomic_opinions
            WHERE taxon_id = 2 AND opinion_type = 'PLACED_IN' AND is_accepted = 1
        """)
        assert cursor.fetchone()[0] == 1
        conn.close()

    # --- API / Composite tests ---

    def test_opinions_named_query(self, client):
        """taxon_opinions named query should return opinions for a taxon."""
        response = client.get('/api/queries/taxon_opinions/execute?taxon_id=2')
        assert response.status_code == 200
        data = response.json()
        assert data['row_count'] == 2
        # Accepted should come first (ORDER BY is_accepted DESC)
        assert data['rows'][0]['is_accepted'] == 1
        assert data['rows'][0]['related_taxon_name'] == 'Trilobita'

    def test_composite_rank_detail_includes_opinions(self, client):
        """Composite rank_detail should include opinions for taxa with opinions."""
        response = client.get('/api/composite/rank_detail?id=2')
        assert response.status_code == 200
        data = response.json()
        assert 'opinions' in data
        assert len(data['opinions']) == 2
        # Accepted first
        assert data['opinions'][0]['is_accepted'] == 1

    def test_composite_rank_detail_no_opinions(self, client):
        """Taxa without opinions should have empty opinions list."""
        # Trilobita (id=1) has no opinions
        response = client.get('/api/composite/rank_detail?id=1')
        assert response.status_code == 200
        data = response.json()
        assert 'opinions' in data
        assert len(data['opinions']) == 0

    # --- Manifest tests ---

    def test_rank_detail_manifest_has_opinions_sub_query(self, client):
        """rank_detail manifest should have opinions in sub_queries."""
        response = client.get('/api/manifest')
        manifest = response.json()['manifest']
        rank_detail = manifest['views']['rank_detail']
        assert 'opinions' in rank_detail['sub_queries']
        assert rank_detail['sub_queries']['opinions']['query'] == 'taxon_opinions'

    def test_rank_detail_manifest_has_opinions_section(self, client):
        """rank_detail manifest should have opinions linked_table section."""
        response = client.get('/api/manifest')
        manifest = response.json()['manifest']
        sections = manifest['views']['rank_detail']['sections']
        opinion_sections = [s for s in sections if s.get('data_key') == 'opinions']
        assert len(opinion_sections) == 1
        assert opinion_sections[0]['type'] == 'linked_table'


# ---------------------------------------------------------------------------
# Taxon-Bibliography Junction
# ---------------------------------------------------------------------------

class TestTaxonBibliography:
    """Tests for taxon_bibliography junction table, queries, and manifest integration."""

    # --- Schema tests ---

    def test_table_exists(self, test_db):
        """taxon_bibliography table should exist."""
        conn = sqlite3.connect(test_db[0])
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='taxon_bibliography'")
        assert cursor.fetchone()[0] == 1
        conn.close()

    def test_columns(self, test_db):
        """taxon_bibliography should have all expected columns."""
        conn = sqlite3.connect(test_db[0])
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(taxon_bibliography)")
        columns = {row[1] for row in cursor.fetchall()}
        expected = {
            'id', 'taxon_id', 'bibliography_id', 'relationship_type',
            'opinion_id', 'match_confidence', 'match_method', 'notes', 'created_at'
        }
        assert expected.issubset(columns)
        conn.close()

    def test_relationship_type_check(self, test_db):
        """Invalid relationship_type should be rejected."""
        conn = sqlite3.connect(test_db[0])
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("""
                INSERT INTO taxon_bibliography (taxon_id, bibliography_id, relationship_type)
                VALUES (100, 10, 'INVALID')
            """)
        conn.close()

    def test_match_confidence_check(self, test_db):
        """Invalid match_confidence should be rejected."""
        conn = sqlite3.connect(test_db[0])
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("""
                INSERT INTO taxon_bibliography (taxon_id, bibliography_id, match_confidence)
                VALUES (100, 10, 'INVALID')
            """)
        conn.close()

    def test_unique_constraint(self, test_db):
        """Duplicate (taxon_id, bibliography_id, relationship_type, opinion_id) should be rejected."""
        conn = sqlite3.connect(test_db[0])
        # Existing row: (102, 12, 'fide', opinion_id=3) — insert duplicate with same opinion_id
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("""
                INSERT INTO taxon_bibliography (taxon_id, bibliography_id, relationship_type, opinion_id, match_confidence, match_method)
                VALUES (102, 12, 'fide', 3, 'high', 'fide_unique')
            """)
        conn.close()

    # --- Data tests ---

    def test_original_description_link(self, test_db):
        """Phacops should be linked to EMMRICH 1839 as original_description."""
        conn = sqlite3.connect(test_db[0])
        cursor = conn.cursor()
        cursor.execute("""
            SELECT tb.relationship_type, tb.match_confidence, b.authors, b.year
            FROM taxon_bibliography tb
            JOIN bibliography b ON tb.bibliography_id = b.id
            WHERE tb.taxon_id = 100 AND tb.relationship_type = 'original_description'
        """)
        row = cursor.fetchone()
        conn.close()
        assert row is not None
        assert row[0] == 'original_description'
        assert row[1] == 'high'
        assert 'EMMRICH' in row[2]
        assert row[3] == 1839

    def test_fide_link(self, test_db):
        """Cryphops should have a fide link to CLARKSON 1969 via opinion."""
        conn = sqlite3.connect(test_db[0])
        cursor = conn.cursor()
        cursor.execute("""
            SELECT tb.relationship_type, tb.opinion_id, b.authors, b.year
            FROM taxon_bibliography tb
            JOIN bibliography b ON tb.bibliography_id = b.id
            WHERE tb.taxon_id = 102 AND tb.relationship_type = 'fide'
        """)
        row = cursor.fetchone()
        conn.close()
        assert row is not None
        assert row[0] == 'fide'
        assert row[1] == 3  # opinion_id (SYNONYM_OF opinion for Cryphops)
        assert 'CLARKSON' in row[2]
        assert row[3] == 1969

    def test_junction_row_count(self, test_db):
        """Should have 3 junction rows (2 original_description + 1 fide)."""
        conn = sqlite3.connect(test_db[0])
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM taxon_bibliography")
        assert cursor.fetchone()[0] == 3
        conn.close()

    # --- Named query tests ---

    def test_taxon_bibliography_list_query(self, client):
        """taxon_bibliography_list should return taxa linked to a bibliography entry."""
        response = client.get('/api/queries/taxon_bibliography_list/execute?bibliography_id=10')
        assert response.status_code == 200
        data = response.json()
        assert data['row_count'] == 1
        assert data['rows'][0]['name'] == 'Phacops'
        assert data['rows'][0]['relationship_type'] == 'original_description'

    def test_taxon_bibliography_query(self, client):
        """taxon_bibliography should return bibliography entries linked to a taxon."""
        response = client.get('/api/queries/taxon_bibliography/execute?taxon_id=101')
        assert response.status_code == 200
        data = response.json()
        assert data['row_count'] == 1
        assert 'RICHTER' in data['rows'][0]['authors']
        assert data['rows'][0]['relationship_type'] == 'original_description'

    # --- Composite detail tests ---

    def test_bibliography_detail_has_taxa(self, client):
        """Composite bibliography_detail should include linked taxa (not LIKE-based genera)."""
        response = client.get('/api/composite/bibliography_detail?id=11')
        assert response.status_code == 200
        data = response.json()
        assert 'taxa' in data
        assert len(data['taxa']) == 1
        assert data['taxa'][0]['name'] == 'Acuticryphops'
        assert data['taxa'][0]['relationship_type'] == 'original_description'

    def test_genus_detail_has_bibliography(self, client):
        """Composite genus_detail should include bibliography sub_query."""
        response = client.get('/api/composite/genus_detail?id=100')
        assert response.status_code == 200
        data = response.json()
        assert 'bibliography' in data
        assert len(data['bibliography']) == 1
        assert 'EMMRICH' in data['bibliography'][0]['authors']

    def test_rank_detail_has_bibliography(self, client):
        """Composite rank_detail should include bibliography sub_query (empty for ranks without links)."""
        # Phacopida (id=2) has no direct bibliography link in test data
        response = client.get('/api/composite/rank_detail?id=2')
        assert response.status_code == 200
        data = response.json()
        assert 'bibliography' in data

    # --- Manifest tests ---

    def test_bibliography_detail_manifest_uses_taxa(self, client):
        """bibliography_detail manifest should use taxon_bibliography_list (not bibliography_genera)."""
        response = client.get('/api/manifest')
        manifest = response.json()['manifest']
        bib_detail = manifest['views']['bibliography_detail']
        assert 'taxa' in bib_detail['sub_queries']
        assert bib_detail['sub_queries']['taxa']['query'] == 'taxon_bibliography_list'

    def test_genus_detail_manifest_has_bibliography(self, client):
        """genus_detail manifest should have bibliography in sub_queries."""
        response = client.get('/api/manifest')
        manifest = response.json()['manifest']
        genus_detail = manifest['views']['genus_detail']
        assert 'bibliography' in genus_detail['sub_queries']
        assert genus_detail['sub_queries']['bibliography']['query'] == 'taxon_bibliography'

    def test_rank_detail_manifest_has_bibliography(self, client):
        """rank_detail manifest should have bibliography in sub_queries."""
        response = client.get('/api/manifest')
        manifest = response.json()['manifest']
        rank_detail = manifest['views']['rank_detail']
        assert 'bibliography' in rank_detail['sub_queries']
        assert rank_detail['sub_queries']['bibliography']['query'] == 'taxon_bibliography'


# ---------------------------------------------------------------------------
# Group A Fix: Spelling variant duplicates resolved
# ---------------------------------------------------------------------------

class TestGroupAFix:
    """Verify spelling variant handling in 0.3.0 DB."""

    DB_PATH = find_trilobita_db()

    def test_dokimocephalidae_is_placeholder(self):
        """Dokimocephalidae should exist as a placeholder with SPELLING_OF assertion."""
        conn = sqlite3.connect(self.DB_PATH)
        row = conn.execute(
            "SELECT is_placeholder FROM taxon WHERE name = 'Dokimocephalidae'"
        ).fetchone()
        assert row is not None and row[0] == 1
        spelling = conn.execute(
            "SELECT predicate FROM assertion "
            "WHERE subject_taxon_id = (SELECT id FROM taxon WHERE name = 'Dokimocephalidae') "
            "AND predicate = 'SPELLING_OF'"
        ).fetchone()
        assert spelling is not None
        conn.close()

    def test_chengkouaspidae_is_placeholder(self):
        """Chengkouaspidae should exist as a placeholder with SPELLING_OF assertion."""
        conn = sqlite3.connect(self.DB_PATH)
        row = conn.execute(
            "SELECT is_placeholder FROM taxon WHERE name = 'Chengkouaspidae'"
        ).fetchone()
        assert row is not None and row[0] == 1
        spelling = conn.execute(
            "SELECT predicate FROM assertion "
            "WHERE subject_taxon_id = (SELECT id FROM taxon WHERE name = 'Chengkouaspidae') "
            "AND predicate = 'SPELLING_OF'"
        ).fetchone()
        assert spelling is not None
        conn.close()

    def test_dokimokephalidae_in_edge_cache(self):
        """Dokimokephalidae should be in default profile edge_cache."""
        conn = sqlite3.connect(self.DB_PATH)
        row = conn.execute(
            "SELECT parent_id FROM classification_edge_cache "
            "WHERE child_id = (SELECT id FROM taxon WHERE name = 'Dokimokephalidae') "
            "AND profile_id = 1"
        ).fetchone()
        conn.close()
        assert row is not None, "Dokimokephalidae not in default profile"

    def test_chengkouaspididae_has_genera(self):
        """Chengkouaspididae should have genera in default profile."""
        conn = sqlite3.connect(self.DB_PATH)
        count = conn.execute(
            "SELECT COUNT(*) FROM classification_edge_cache e "
            "JOIN taxon g ON e.child_id = g.id "
            "WHERE e.parent_id = (SELECT id FROM taxon WHERE name = 'Chengkouaspididae') "
            "AND e.profile_id = 1 AND g.rank = 'Genus'"
        ).fetchone()[0]
        conn.close()
        assert count >= 10


# ---------------------------------------------------------------------------
# Agnostida Order creation
# ---------------------------------------------------------------------------

class TestAgnostidaOrder:
    """Verify Agnostida Order in assertion-centric DB (0.3.0)."""

    DB_PATH = find_trilobita_db()

    def test_agnostida_order_exists(self):
        """Agnostida Order should exist, excluded from default profile (no edge_cache entry)."""
        conn = sqlite3.connect(self.DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, author, year FROM taxon "
            "WHERE name = 'Agnostida' AND rank = 'Order'"
        )
        row = cursor.fetchone()
        assert row is not None
        agnostida_id = row[0]
        assert row[1] == 'SALTER'
        assert row[2] == '1864'
        # Not in default profile edge_cache (excluded from Trilobita by A2011)
        edge = cursor.execute(
            "SELECT parent_id FROM classification_edge_cache "
            "WHERE child_id = ? AND profile_id = 1", (agnostida_id,)
        ).fetchone()
        assert edge is None, "Agnostida should not be in default profile"
        conn.close()

    def test_agnostida_has_10_families(self):
        """Agnostina should have exactly 10 families in default profile edge_cache."""
        conn = sqlite3.connect(self.DB_PATH)
        cursor = conn.cursor()
        agnostina_id = cursor.execute(
            "SELECT id FROM taxon WHERE name = 'Agnostina' AND rank = 'Suborder'"
        ).fetchone()[0]
        cursor.execute(
            "SELECT COUNT(*) FROM classification_edge_cache ec "
            "JOIN taxon t ON ec.child_id = t.id "
            "WHERE ec.parent_id = ? AND ec.profile_id = 1 AND t.rank = 'Family'",
            (agnostina_id,)
        )
        assert cursor.fetchone()[0] == 10
        conn.close()

    def test_agnostida_no_family_opinions(self):
        """No family-level PLACED_IN assertions for Agnostida (undisputed membership)."""
        conn = sqlite3.connect(self.DB_PATH)
        cursor = conn.cursor()
        agnostida_id = cursor.execute(
            "SELECT id FROM taxon WHERE name = 'Agnostida' AND rank = 'Order'"
        ).fetchone()[0]
        cursor.execute(
            "SELECT COUNT(*) FROM assertion a "
            "JOIN taxon t ON a.subject_taxon_id = t.id "
            "WHERE a.object_taxon_id = ? AND t.rank = 'Family' AND a.predicate = 'PLACED_IN'",
            (agnostida_id,)
        )
        assert cursor.fetchone()[0] == 0
        conn.close()

    def test_agnostida_order_assertions(self):
        """Agnostida should have PLACED_IN assertions from multiple references."""
        conn = sqlite3.connect(self.DB_PATH)
        cursor = conn.cursor()
        agnostida_id = cursor.execute(
            "SELECT id FROM taxon WHERE name = 'Agnostida' AND rank = 'Order'"
        ).fetchone()[0]
        cursor.execute(
            "SELECT object_taxon_id, reference_id FROM assertion "
            "WHERE subject_taxon_id = ? AND predicate = 'PLACED_IN' "
            "ORDER BY reference_id",
            (agnostida_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        assert len(rows) >= 2
        # Both should place Agnostida under Trilobita (id=1)
        for row in rows:
            assert row[0] == 1  # object_taxon_id = Trilobita

    def test_order_uncertain_reduced(self):
        """Order Uncertain should have 63 families in default profile
        (68 minus 5 families merged by Adrain 2011: Bohemillidae, Pagodiidae,
        Pilekiidae, Saukiidae, Scutelluidae)."""
        conn = sqlite3.connect(self.DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM classification_edge_cache ec "
            "JOIN taxon t ON ec.child_id = t.id "
            "WHERE ec.parent_id = 144 AND ec.profile_id = 1 AND t.rank = 'Family'"
        )
        assert cursor.fetchone()[0] == 63
        conn.close()

    def test_total_assertions_count(self):
        """Total assertions: PLACED_IN 7346 + SPELLING_OF 2 + SYNONYM_OF 1194 + RANK_AS 29 = 8571.

        0.3.8: +13 PLACED_IN — each Treatise "Subfamily/Family UNCERTAIN" is its
        own placeholder under its own parent (previously one shared taxon, whose
        repeated placements were dropped); 1997 ch4/ch5 regenerated from the PDF.
        0.3.11: +113 SYNONYM_OF from the Treatise 1997 synonym lines.
        0.3.12: +29 RANK_AS Subgenus and +29 PLACED_IN for the 1997 subgenera.

        0.3.6: -5 PLACED_IN (merged junior families no longer fall back to
        Uncertain), +5 Adrain 2011 family synonyms, +2 alternative seniors
        (X or Y), -1 bogus "either" synonym; canonical duplicate absorbed.
        """
        conn = sqlite3.connect(self.DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM assertion")
        assert cursor.fetchone()[0] == 8571
        conn.close()


# ---------------------------------------------------------------------------
# SPELLING_OF Opinion Type for Orthographic Variants
# ---------------------------------------------------------------------------

class TestSpellingOfOpinions:
    """Verify SPELLING_OF opinion type and placeholder entries for orthographic variants."""

    DB_PATH = find_trilobita_db()

    def test_spelling_of_type_allowed(self, test_db):
        """SPELLING_OF should be accepted by CHECK constraint in test DB."""
        conn = sqlite3.connect(test_db[0])
        # Insert a placeholder taxon
        conn.execute(
            "INSERT INTO taxonomic_ranks (id, name, rank, is_placeholder, uid, uid_method, uid_confidence) "
            "VALUES (999, 'TestVariant', 'Family', 1, 'scoda:taxon:family:TestVariant', 'name', 'high')"
        )
        # Insert SPELLING_OF opinion — should not raise
        conn.execute(
            "INSERT INTO taxonomic_opinions (taxon_id, opinion_type, related_taxon_id, "
            "assertion_status, curation_confidence, is_accepted) "
            "VALUES (999, 'SPELLING_OF', 10, 'asserted', 'high', 1)"
        )
        conn.commit()
        row = conn.execute(
            "SELECT opinion_type FROM taxonomic_opinions WHERE taxon_id = 999"
        ).fetchone()
        assert row[0] == 'SPELLING_OF'
        conn.close()

    def test_dokimocephalidae_placeholder(self):
        """Dokimocephalidae should exist as placeholder (is_placeholder=1)."""
        conn = sqlite3.connect(self.DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, is_placeholder "
            "FROM taxon WHERE name = 'Dokimocephalidae' AND rank = 'Family'"
        )
        row = cursor.fetchone()
        conn.close()
        assert row is not None, "Dokimocephalidae placeholder not found"
        assert row[1] == 1  # is_placeholder

    def test_dokimocephalidae_opinion(self):
        """Dokimocephalidae should have SPELLING_OF assertion pointing to Dokimokephalidae (id=134)."""
        conn = sqlite3.connect(self.DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT a.predicate, a.object_taxon_id, t.name "
            "FROM assertion a "
            "JOIN taxon t ON a.object_taxon_id = t.id "
            "WHERE a.subject_taxon_id = ("
            "  SELECT id FROM taxon WHERE name = 'Dokimocephalidae' AND is_placeholder = 1"
            ") AND a.predicate = 'SPELLING_OF'"
        )
        row = cursor.fetchone()
        conn.close()
        assert row is not None, "SPELLING_OF assertion for Dokimocephalidae not found"
        assert row[0] == 'SPELLING_OF'
        assert row[1] == 134  # Dokimokephalidae
        assert row[2] == 'Dokimokephalidae'

    def test_chengkouaspidae_opinion(self):
        """Chengkouaspidae should have SPELLING_OF assertion pointing to Chengkouaspididae (id=36)."""
        conn = sqlite3.connect(self.DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT a.predicate, a.object_taxon_id, t.name "
            "FROM assertion a "
            "JOIN taxon t ON a.object_taxon_id = t.id "
            "WHERE a.subject_taxon_id = ("
            "  SELECT id FROM taxon WHERE name = 'Chengkouaspidae' AND is_placeholder = 1"
            ") AND a.predicate = 'SPELLING_OF'"
        )
        row = cursor.fetchone()
        conn.close()
        assert row is not None, "SPELLING_OF assertion for Chengkouaspidae not found"
        assert row[0] == 'SPELLING_OF'
        assert row[1] == 36   # Chengkouaspididae
        assert row[2] == 'Chengkouaspididae'


# ---------------------------------------------------------------------------
# SYNONYM_OF Opinion Type (T-4 Migration)
# ---------------------------------------------------------------------------

class TestSynonymOfOpinions:
    """Verify SYNONYM_OF opinions and synonyms backward-compat VIEW."""

    def test_synonym_of_type_allowed(self, test_db):
        """SYNONYM_OF with synonym_type should be accepted by CHECK constraints."""
        conn = sqlite3.connect(test_db[0])
        conn.execute(
            "INSERT INTO taxonomic_opinions (taxon_id, opinion_type, related_taxon_id, "
            "assertion_status, curation_confidence, is_accepted, synonym_type) "
            "VALUES (200, 'SYNONYM_OF', 100, 'asserted', 'high', 1, 'j.o.s.')"
        )
        conn.commit()
        row = conn.execute(
            "SELECT opinion_type, synonym_type FROM taxonomic_opinions "
            "WHERE taxon_id = 200 AND opinion_type = 'SYNONYM_OF'"
        ).fetchone()
        assert row[0] == 'SYNONYM_OF'
        assert row[1] == 'j.o.s.'
        conn.close()

    def test_synonym_type_check_constraint(self, test_db):
        """Invalid synonym_type should be rejected by CHECK constraint."""
        conn = sqlite3.connect(test_db[0])
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO taxonomic_opinions (taxon_id, opinion_type, related_taxon_id, synonym_type) "
                "VALUES (200, 'SYNONYM_OF', 100, 'INVALID')"
            )
        conn.close()

    def test_synonym_type_null_for_non_synonym(self, test_db):
        """synonym_type should be NULL for non-SYNONYM_OF opinions."""
        conn = sqlite3.connect(test_db[0])
        row = conn.execute(
            "SELECT synonym_type FROM taxonomic_opinions WHERE opinion_type = 'PLACED_IN' AND id = 1"
        ).fetchone()
        assert row[0] is None
        conn.close()

    def test_synonyms_view_exists(self, test_db):
        """synonyms should be a VIEW (not a table)."""
        conn = sqlite3.connect(test_db[0])
        row = conn.execute(
            "SELECT type FROM sqlite_master WHERE name = 'synonyms'"
        ).fetchone()
        assert row is not None
        assert row[0] == 'view'
        conn.close()

    def test_synonyms_view_returns_data(self, test_db):
        """synonyms VIEW should return SYNONYM_OF opinions in backward-compat format."""
        conn = sqlite3.connect(test_db[0])
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM synonyms WHERE junior_taxon_id = 102")
        row = cursor.fetchone()
        conn.close()
        assert row is not None
        # Should have: id, junior_taxon_id, senior_taxon_name, senior_taxon_id,
        # synonym_type, fide_author, fide_year, notes

    def test_taxon_bibliography_opinion_id(self, test_db):
        """taxon_bibliography should use opinion_id (not synonym_id)."""
        conn = sqlite3.connect(test_db[0])
        cols = {row[1] for row in conn.execute("PRAGMA table_info(taxon_bibliography)").fetchall()}
        assert 'opinion_id' in cols
        assert 'synonym_id' not in cols
        conn.close()

    def test_genus_synonyms_query_uses_opinions(self, client):
        """genus_synonyms query should return synonym data for Cryphops from opinions table."""
        response = client.get('/api/queries/genus_synonyms/execute?genus_id=102')
        assert response.status_code == 200
        data = response.json()
        assert data['row_count'] == 1
        row = data['rows'][0]
        assert row['senior_taxon_id'] == 101
        assert row['synonym_type'] == 'j.s.s.'


class TestTemporalCodeFill:
    """Verify temporal_code auto-fill from raw_entry for valid genera."""

    DB_PATH = find_trilobita_db()

    def test_only_one_ja2002_genus_missing_temporal_code(self):
        """Among JA2002 genera (with raw_entry), only Dignagnostus should lack temporal_code."""
        conn = sqlite3.connect(self.DB_PATH)
        rows = conn.execute(
            "SELECT name FROM taxon "
            "WHERE rank = 'Genus' AND is_valid = 1 "
            "AND raw_entry IS NOT NULL "
            "AND (temporal_code IS NULL OR temporal_code = '') "
            "ORDER BY name"
        ).fetchall()
        conn.close()
        names = [r[0] for r in rows]
        assert names == ['Dignagnostus'], f"Expected only Dignagnostus, got {names}"

    def test_compound_temporal_codes(self):
        """Genera with compound temporal codes (e.g., USIL/LDEV) should be filled correctly."""
        conn = sqlite3.connect(self.DB_PATH)
        cases = {
            'Andinacaste': 'USIL/LDEV',
            'Archaeopleura': 'UCAM/LORD',
            'Carniphillipsia': 'PENN/LPERM',
            'Eoleonaspis': 'UORD/LSIL',
        }
        for name, expected in cases.items():
            row = conn.execute(
                "SELECT temporal_code FROM taxon "
                "WHERE name = ? AND rank = 'Genus'", (name,)
            ).fetchone()
            assert row is not None, f"{name} not found"
            assert row[0] == expected, f"{name}: expected {expected}, got {row[0]}"
        conn.close()

    def test_edge_case_genera(self):
        """Genera with non-standard raw_entry patterns should have correct temporal_code."""
        conn = sqlite3.connect(self.DB_PATH)
        # These had tricky patterns: bracket after code, INDET. prefix, etc.
        cases = {
            'Granularaspis': 'LCAM',    # "; LCAM [replacement name...]."
            'Holubaspis': 'LORD',        # "; LORD [replacement name...]."
            'Protillaenus': 'UCAM',      # "; UCAM, [j.s.s. of...]."
            'Microdiscus': 'ORD',        # "; ORD? [juvenile...]."
            'Chambersiellus': 'LCAM',    # "INDET. LCAM."
        }
        for name, expected in cases.items():
            row = conn.execute(
                "SELECT temporal_code FROM taxon "
                "WHERE name = ? AND rank = 'Genus'", (name,)
            ).fetchone()
            assert row is not None, f"{name} not found"
            assert row[0] == expected, f"{name}: expected {expected}, got {row[0]}"
        conn.close()


class TestCountryIdConsistency:
    """T-5: country_id should match the country in taxon.location."""

    DB_PATH = find_trilobita_db()
    PC_DB_PATH = find_paleocore_db()

    def test_country_id_match_rate(self):
        """At least 95% of genus_locations should have country_id matching location text."""
        conn = sqlite3.connect(self.DB_PATH)
        conn.execute(f"ATTACH DATABASE '{self.PC_DB_PATH}' AS pc")
        rows = conn.execute("""
            SELECT COUNT(*) as total,
                   SUM(CASE WHEN t.location LIKE '%' || c.name THEN 1 ELSE 0 END) as matched
            FROM genus_locations gl
            JOIN taxon t ON gl.genus_id = t.id
            JOIN pc.countries c ON gl.country_id = c.id
            WHERE t.location IS NOT NULL
        """).fetchone()
        conn.close()
        total, matched = rows
        rate = matched * 100.0 / total
        assert rate >= 95.0, f"country_id match rate {rate:.1f}% < 95%"

    def test_china_not_mapped_to_england(self):
        """China locations should not be mapped to England (was the biggest error)."""
        conn = sqlite3.connect(self.DB_PATH)
        conn.execute(f"ATTACH DATABASE '{self.PC_DB_PATH}' AS pc")
        count = conn.execute("""
            SELECT COUNT(*) FROM genus_locations gl
            JOIN taxon t ON gl.genus_id = t.id
            JOIN pc.countries c ON gl.country_id = c.id
            WHERE t.location LIKE '%China' AND c.name = 'England'
        """).fetchone()[0]
        conn.close()
        assert count == 0, f"{count} China locations still mapped to England"

    def test_formation_not_country_name(self):
        """Genera with location=NULL should not have country names as formation."""
        conn = sqlite3.connect(self.DB_PATH)
        conn.execute(f"ATTACH DATABASE '{self.PC_DB_PATH}' AS pc")
        rows = conn.execute("""
            SELECT t.name, t.formation FROM taxon t
            JOIN pc.countries c ON t.formation = c.name
            WHERE t.rank = 'Genus' AND t.location IS NULL
        """).fetchall()
        conn.close()
        assert len(rows) == 0, f"Found {len(rows)} genera with country as formation: {rows[:5]}"

    def test_type1_genera_have_locations(self):
        """Previously misaligned Type 1 genera should now have genus_locations entries."""
        conn = sqlite3.connect(self.DB_PATH)
        conn.execute(f"ATTACH DATABASE '{self.PC_DB_PATH}' AS pc")
        type1_genera = ['Culipagnostus', 'Girvanagnostus', 'Harpesoides',
                        'Helioharpes', 'Phlysacium', 'Rudagnostus',
                        'Tetralichas', 'Trigonoproetus']
        for name in type1_genera:
            row = conn.execute("""
                SELECT gl.id FROM genus_locations gl
                JOIN taxon t ON gl.genus_id = t.id
                WHERE t.name = ?
            """, (name,)).fetchone()
            assert row is not None, f"{name} has no genus_locations entry"
        conn.close()


class TestCountryQueriesUseRegionId:
    """Country queries must join genus_locations.region_id (pc.geographic_regions ids),
    not genus_locations.country_id (pc.countries ids — a different id space)."""

    DB_PATH = find_trilobita_db()
    PC_DB_PATH = find_paleocore_db()

    def _conn(self):
        conn = sqlite3.connect(self.DB_PATH)
        conn.execute(f"ATTACH DATABASE '{self.PC_DB_PATH}' AS pc")
        queries = dict(conn.execute("SELECT name, sql FROM ui_queries"))
        return conn, queries

    def test_no_country_id_join_to_geographic_regions(self):
        conn, queries = self._conn()
        conn.close()
        for name in ('countries_list', 'country_detail', 'genera_by_country'):
            assert 'gl.country_id' not in queries[name], f"{name} still uses gl.country_id"

    def test_all_country_queries_agree_with_country_genera(self):
        conn, q = self._conn()
        listed = {r[0]: r[3] for r in conn.execute(q['countries_list'])}
        countries = conn.execute(
            "SELECT id, name FROM pc.geographic_regions "
            "WHERE level = 'country' AND parent_id IS NULL").fetchall()
        for cid, name in countries:
            expected = {r[0] for r in conn.execute(q['country_genera'], {'country_id': cid})}
            by_name = {r[0] for r in conn.execute(q['genera_by_country'], {'country_name': name})}
            detail = conn.execute(q['country_detail'], {'country_id': cid}).fetchone()[3]
            assert by_name == expected, f"genera_by_country({name}) != country_genera({cid})"
            assert detail == len(expected), f"country_detail({name}) {detail} != {len(expected)}"
            assert listed[cid] == len(expected), f"countries_list({name}) {listed[cid]} != {len(expected)}"
        conn.close()

    def test_south_korea_genera(self):
        conn, q = self._conn()
        rows = conn.execute(q['genera_by_country'], {'country_name': 'South Korea'}).fetchall()
        names = {r[1] for r in rows}
        conn.close()
        assert len({r[0] for r in rows}) == 31
        assert 'Coreanocephalus' in names
        assert 'Tadjikia' not in names  # Central Asian genus returned by the old buggy join


class TestPaleocoreCountryDetailRegionCount:
    """paleocore country_detail must link countries -> geographic_regions by uid,
    not by id (the two tables use different id spaces)."""

    PC_DB_PATH = find_paleocore_db()

    def test_region_count_matches_geographic_regions(self):
        conn = sqlite3.connect(self.PC_DB_PATH)
        sql = conn.execute(
            "SELECT sql FROM ui_queries WHERE name = 'country_detail'").fetchone()[0]
        pairs = conn.execute(
            "SELECT c.id, g.id FROM countries c "
            "JOIN geographic_regions g ON g.uid = c.uid AND g.level = 'country'").fetchall()
        assert len(pairs) >= 60
        for country_id, gr_id in pairs:
            expected = conn.execute(
                "SELECT COUNT(*) FROM geographic_regions "
                "WHERE parent_id = ? AND level = 'region'", (gr_id,)).fetchone()[0]
            got = conn.execute(sql, {'id': country_id}).fetchone()[3]
            assert got == expected, f"country {country_id}: {got} != {expected}"
        china = conn.execute(sql, {'id': conn.execute(
            "SELECT id FROM countries WHERE name = 'China'").fetchone()[0]}).fetchone()
        conn.close()
        assert china[3] == 48


class TestQueryParamsJsonIsMapping:
    """params_json must be a name -> type mapping. Engines up to 0.3.10 merge it
    with {**db_params, **params}; a JSON list fails with
    "'list' object is not a mapping"."""

    @pytest.mark.parametrize('db_path', [find_paleocore_db(), find_trilobita_db()])
    def test_params_json_is_object(self, db_path):
        conn = sqlite3.connect(db_path)
        rows = conn.execute(
            "SELECT name, params_json FROM ui_queries WHERE params_json IS NOT NULL").fetchall()
        conn.close()
        bad = [name for name, pj in rows if not isinstance(json.loads(pj), dict)]
        assert not bad, f"{os.path.basename(db_path)}: list-form params_json in {bad}"


class TestJA2002SynonymyAndAdrainMerges:
    """0.3.6: JA2002 synonym parsing, genus validity, Adrain 2011 family merges."""

    DB_PATH = find_trilobita_db()

    def _q(self, sql, params=()):
        conn = sqlite3.connect(self.DB_PATH)
        rows = conn.execute(sql, params).fetchall()
        conn.close()
        return rows

    def test_no_bogus_either_taxon(self):
        assert self._q("SELECT id FROM taxon WHERE name = 'either'") == []

    def test_alternative_seniors_are_questionable(self):
        rows = self._q("""
            SELECT s.name, o.name, a.assertion_status FROM assertion a
            JOIN taxon s ON s.id = a.subject_taxon_id JOIN taxon o ON o.id = a.object_taxon_id
            WHERE a.predicate = 'SYNONYM_OF' AND a.reference_id = 2132
              AND s.name IN ('Innitagnostus', 'Mauraspis')""")
        assert sorted(rows) == [
            ('Innitagnostus', 'Agnostus', 'questionable'),
            ('Innitagnostus', 'Micragnostus', 'questionable'),
            ('Mauraspis', 'Isoprusia', 'questionable'),
            ('Mauraspis', 'Koneprusia', 'questionable'),
        ]

    def test_ja2002_synonyms_keep_source_note(self):
        n = self._q("""SELECT COUNT(*) FROM assertion WHERE predicate = 'SYNONYM_OF'
                       AND reference_id = 2132 AND (notes IS NULL OR notes = '')""")[0][0]
        assert n == 0

    def test_ja2002_synonyms_are_invalid(self):
        rows = self._q("""
            SELECT name FROM taxon WHERE rank = 'Genus' AND is_valid = 1
              AND id IN (SELECT subject_taxon_id FROM assertion
                         WHERE predicate = 'SYNONYM_OF' AND reference_id = 2132)""")
        assert [r[0] for r in rows] == ['Maurotarion']  # nomen protectum, JA2002 NOTE 5

    def test_nomen_oblitum_and_reported_genera(self):
        valid = dict(self._q("""SELECT name, is_valid FROM taxon WHERE rank = 'Genus'
            AND name IN ('Goniopleura', 'Maurotarion', 'Quadraticephalus', 'Hsuaspis')"""))
        assert valid == {'Goniopleura': 0, 'Maurotarion': 1,
                         'Quadraticephalus': 0, 'Hsuaspis': 0}

    def test_adrain_family_merges_in_profile1(self):
        merged = self._q("""
            SELECT s.name, o.name FROM assertion a
            JOIN taxon s ON s.id = a.subject_taxon_id JOIN taxon o ON o.id = a.object_taxon_id
            WHERE a.predicate = 'SYNONYM_OF' AND a.reference_id = 2131""")
        assert ('Saukiidae', 'Dikelocephalidae') in merged
        assert len(merged) >= 5
        junior = [m[0] for m in merged]
        ph = ",".join("?" * len(junior))
        edges = self._q(f"""
            SELECT COUNT(*) FROM classification_edge_cache e
            JOIN taxon c ON c.id = e.child_id JOIN taxon p ON p.id = e.parent_id
            WHERE e.profile_id = 1 AND (c.name IN ({ph}) OR p.name IN ({ph}))""",
            (*junior, *junior))[0][0]
        assert edges == 0
        parent = self._q("""
            SELECT p.name FROM classification_edge_cache e
            JOIN taxon c ON c.id = e.child_id JOIN taxon p ON p.id = e.parent_id
            WHERE e.profile_id = 1 AND c.name = 'Platysaukia'""")
        assert parent == [('Dikelocephalidae',)]


# ═══════════════════════════════════════════════════════════════════════
# Assertion DB — editable_entities manifest validation
# ═══════════════════════════════════════════════════════════════════════

class TestAssertionDBEditableEntities:
    """Validate the editable_entities section in assertion DB manifest."""

    @pytest.fixture(autouse=True)
    def setup(self):
        import sys, os
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
        from db_path import find_assertion_db
        self.DB_PATH = find_assertion_db()

    def _get_manifest(self):
        import sqlite3, json
        conn = sqlite3.connect(self.DB_PATH)
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT manifest_json FROM ui_manifest WHERE name = 'default'"
        ).fetchone()
        conn.close()
        return json.loads(row['manifest_json'])

    def test_editable_entities_exist(self):
        """Manifest contains editable_entities section."""
        m = self._get_manifest()
        assert 'editable_entities' in m
        entities = m['editable_entities']
        assert 'taxon' in entities
        assert 'assertion' in entities
        assert 'reference' in entities
        assert 'classification_profile' in entities

    def test_taxon_entity_schema(self):
        """Taxon entity has correct table, pk, fields."""
        e = self._get_manifest()['editable_entities']['taxon']
        assert e['table'] == 'taxon'
        assert e['pk'] == 'id'
        assert 'name' in e['fields']
        assert 'rank' in e['fields']
        assert e['fields']['name']['required'] is True
        assert e['fields']['rank']['required'] is True
        assert 'enum' in e['fields']['rank']

    def test_assertion_entity_schema(self):
        """Assertion entity has correct FK references and hooks."""
        e = self._get_manifest()['editable_entities']['assertion']
        assert e['table'] == 'assertion'
        assert e['fields']['subject_taxon_id']['fk'] == 'taxon.id'
        assert e['fields']['object_taxon_id']['fk'] == 'taxon.id'
        assert e['fields']['reference_id']['fk'] == 'reference.id'
        assert len(e.get('hooks', [])) > 0

    def test_reference_entity_no_delete(self):
        """Reference entity should not allow delete."""
        e = self._get_manifest()['editable_entities']['reference']
        assert 'delete' not in e['operations']
        assert 'create' in e['operations']
        assert 'read' in e['operations']
        assert 'update' in e['operations']

    def test_manifest_validation_passes(self):
        """Manifest passes scoda-engine validation with editable_entities."""
        import sqlite3, json
        from scoda_engine_core.validate_manifest import validate_manifest
        conn = sqlite3.connect(self.DB_PATH)
        conn.row_factory = sqlite3.Row
        manifest = json.loads(conn.execute(
            "SELECT manifest_json FROM ui_manifest WHERE name = 'default'"
        ).fetchone()['manifest_json'])
        queries = {r['name'] for r in conn.execute("SELECT name FROM ui_queries")}
        conn.close()
        errors, warnings = validate_manifest(manifest, queries)
        assert errors == [], f"Manifest validation errors: {errors}"

    def test_field_fk_references_valid_tables(self):
        """All FK references point to existing tables."""
        import sqlite3
        conn = sqlite3.connect(self.DB_PATH)
        conn.row_factory = sqlite3.Row
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()}
        conn.close()

        entities = self._get_manifest()['editable_entities']
        for ename, edef in entities.items():
            for fname, fdef in edef.get('fields', {}).items():
                if isinstance(fdef, dict) and fdef.get('fk'):
                    fk_table = fdef['fk'].split('.')[0]
                    assert fk_table in tables, \
                        f"{ename}.{fname}: FK table '{fk_table}' not in DB"



def _latest_pkg_db(pkg):
    import glob as _glob
    import re as _re
    root = os.path.join(os.path.dirname(__file__), '..', 'db')
    cands = _glob.glob(os.path.join(root, f'{pkg}-*.db'))
    def key(p):
        m = _re.search(rf'{pkg}-(\d+)\.(\d+)\.(\d+)\.db$', p)
        return tuple(int(x) for x in m.groups()) if m else (-1,)
    return max(cands, key=key)


class TestTreatiseSynonymDirection:
    """Treatise sources list '= Junior' under the senior name; the assertion must
    be  junior SYNONYM_OF senior  (as in trilobita and the synonyms view)."""

    PKGS = ['brachiopoda', 'graptolithina', 'mollusca', 'porifera']

    def _q(self, pkg, sql, params=()):
        conn = sqlite3.connect(_latest_pkg_db(pkg))
        rows = conn.execute(sql, params).fetchall()
        conn.close()
        return rows

    def _syn(self, pkg, junior, senior):
        return self._q(pkg, """
            SELECT a.synonym_type, a.notes FROM assertion a
            JOIN taxon s ON s.id = a.subject_taxon_id
            JOIN taxon o ON o.id = a.object_taxon_id
            WHERE a.predicate = 'SYNONYM_OF' AND s.name = ? AND o.name = ?""",
            (junior, senior))

    def test_parser_cases(self):
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
        from treatise_synonyms import parse_treatise_synonym as p
        r = p("Pharetra BOLTON, 1798 (j.s.s.)")
        assert (r['name'], r['author'], r['year'], r['synonym_type']) == \
            ('Pharetra', 'BOLTON', '1798', 'j.s.s.')
        assert p("Lyttonia (Digilia) DE GREGORIO, 1930 (j.s.s.)")['name'] == 'Digilia'
        assert p("?Ajacicyathus BEDF.-B., 1939 (j.s.s.)")['status'] == 'questionable'
        assert p("Rhynchonella d'ORBIGNY, 1851 in 1848-1851, nom. null.")['author'] == "d'ORBIGNY"
        assert p("Graptolithus bryonoides HALL, 1858") is None          # binomen
        assert p("Acanthograptus [Dendroidea, not this] (homonym)") is None
        assert p("non Leptella REUTER, 1893 (homonym)") is None

    def test_lingula_juniors(self):
        assert self._syn('brachiopoda', 'Pharetra', 'Lingula') == [('j.s.s.', 'j.s.s.')]
        assert self._syn('brachiopoda', 'Lingula', 'Pharetra') == []
        assert self._q('brachiopoda', "SELECT author, year, is_valid FROM taxon WHERE name='Pharetra'") \
            == [('BOLTON', '1798', 0)]

    def test_didymograptus_juniors(self):
        assert len(self._syn('graptolithina', 'Cladograptus', 'Didymograptus')) == 2  # 1955, 1970
        assert self._syn('graptolithina', 'Didymograptus', 'Cladograptus') == []
        assert self._q('graptolithina', "SELECT year, is_valid FROM taxon WHERE name='Cladograptus'") \
            == [('1852', 0)]

    @pytest.mark.parametrize('pkg', PKGS)
    def test_seniors_are_placed(self, pkg):
        """Every senior (object) must be a taxon some source places; before the
        fix most subjects were the placed senior and objects were bare juniors."""
        bad = self._q(pkg, """
            SELECT COUNT(*) FROM assertion a
            WHERE a.predicate = 'SYNONYM_OF'
              AND a.object_taxon_id NOT IN
                  (SELECT subject_taxon_id FROM assertion WHERE predicate = 'PLACED_IN')""")[0][0]
        assert bad == 0

    @pytest.mark.parametrize('pkg', PKGS)
    def test_unplaced_juniors_invalid(self, pkg):
        bad = self._q(pkg, """
            SELECT t.name FROM taxon t
            WHERE t.is_valid = 1
              AND t.id IN (SELECT subject_taxon_id FROM assertion WHERE predicate = 'SYNONYM_OF')
              AND t.id NOT IN (SELECT subject_taxon_id FROM assertion WHERE predicate = 'PLACED_IN')""")
        assert bad == []


class TestTaxonNameRules:
    """scoda-engine taxon search convention (docs/TAXON_SEARCH.md): taxon.name
    holds the name only, in Latin letters, one row per (folded) name."""

    PKGS = ['trilobita', 'brachiopoda', 'graptolithina', 'mollusca', 'porifera',
            'bryozoa', 'coelenterata', 'echinodermata', 'hexapoda',
            'chelicerata', 'ostracoda']
    NAME_RULE = r'^[A-Za-zÀ-ÿĀ-žŠšŽž .()-]+$'
    JUNK = {'and', 'the', 'see', 'in', 'le', 'ko', 'murray', 'un', 'u', 'unce'}

    def _names(self, pkg):
        conn = sqlite3.connect(_latest_pkg_db(pkg))
        rows = conn.execute("SELECT name, rank FROM taxon").fetchall()
        conn.close()
        return rows

    @pytest.mark.parametrize('pkg', PKGS)
    def test_names_follow_rule(self, pkg):
        import re as _re
        bad = [n for n, _ in self._names(pkg)
               if not _re.match(self.NAME_RULE, n)
               or _re.fullmatch(r'[A-Z]\.', n)
               or n[:1].islower()
               or n.lower() in self.JUNK]
        assert bad == []

    @pytest.mark.parametrize('pkg', PKGS)
    def test_no_folded_duplicates(self, pkg):
        """Kloucekia/Kloučekia must not be two taxa. Homonyms with the very same
        spelling (e.g. Acheilus CLARK / RAYMOND) are legitimate."""
        import re as _re
        import unicodedata
        def fold(s):
            s = unicodedata.normalize('NFKD', s)
            return _re.sub(r'[^a-z]', '', ''.join(c for c in s if not unicodedata.combining(c)).lower())
        groups = {}
        for n, r in self._names(pkg):
            groups.setdefault((fold(n), r), set()).add(n)
        assert [sorted(v) for v in groups.values() if len(v) > 1] == []

    def test_questionable_family_header(self):
        """JA2002 'Family ASAPHIDAE?': genus placed questionably in Asaphidae."""
        conn = sqlite3.connect(find_trilobita_db())
        rows = conn.execute("""
            SELECT a.assertion_status FROM assertion a
            JOIN taxon s ON s.id = a.subject_taxon_id
            JOIN taxon o ON o.id = a.object_taxon_id
            WHERE a.predicate = 'PLACED_IN' AND s.name = 'Rhinaspis'
              AND o.name = 'Asaphidae'""").fetchall()
        conn.close()
        assert rows == [('questionable',)]


class TestPoriferaRegenerated:
    """porifera 0.1.3: Treatise sources regenerated from the PDFs (devlog 148)."""

    def _q(self, sql, params=()):
        conn = sqlite3.connect(_latest_pkg_db('porifera'))
        rows = conn.execute(sql, params).fetchall()
        conn.close()
        return rows

    def test_three_profiles(self):
        assert [n for (n,) in self._q("SELECT name FROM classification_profile ORDER BY id")] == [
            'Treatise 1955', 'Treatise Archaeocyatha 1972', 'Treatise Revised 2003-2015']

    def test_newest_volume_wins_in_revised_profile(self):
        """Girtyocoelia: Girtyocoeliidae in 2004 vol. 3, Enoplocoeliinae in 2015 vol. 4."""
        assert self._q("""
            SELECT p.name FROM classification_edge_cache e
            JOIN taxon t ON t.id = e.child_id JOIN taxon p ON p.id = e.parent_id
            WHERE e.profile_id = 3 AND t.name = 'Girtyocoelia'""") == [('Enoplocoeliinae',)]

    def test_no_family_names_on_genus_rows(self):
        assert self._q("""SELECT name FROM taxon WHERE rank = 'Genus'
                          AND (name LIKE '%idae' OR name LIKE '%inae')""") == []

    def test_nom_nov_year_is_the_new_names_year(self):
        assert self._q("SELECT author, year FROM taxon WHERE name = 'Valhalla'") == [('DELAUB.', '1955')]

    def test_all_temporal_codes_map_to_mya(self):
        assert self._q("""SELECT DISTINCT temporal_code FROM taxon
                          WHERE COALESCE(temporal_code, '') <> ''
                            AND temporal_code NOT IN (SELECT code FROM temporal_code_mya)""") == []

    def test_single_demospongiae_class(self):
        assert self._q("SELECT name FROM taxon WHERE rank = 'Class' AND name LIKE 'Demospong%'") \
            == [('Demospongea',), ('Demospongiae',)] or \
            self._q("SELECT COUNT(*) FROM classification_edge_cache e JOIN taxon p ON p.id = e.parent_id "
                    "WHERE e.profile_id = 3 AND p.name = 'Demospongea'") == [(0,)]


class TestAuthorityParsing:
    """Treatise builds split 'AUTHOR, YEAR, p. N, nom. nov. pro …' with
    taxon_names.parse_authority(): no year or page text left in author."""

    PKGS = ['brachiopoda', 'graptolithina', 'mollusca', 'porifera', 'bryozoa',
            'coelenterata', 'echinodermata', 'hexapoda', 'chelicerata', 'ostracoda']

    @pytest.mark.parametrize('pkg', PKGS)
    def test_no_year_in_author(self, pkg):
        import re as _re
        conn = sqlite3.connect(_latest_pkg_db(pkg))
        rows = conn.execute("SELECT name, author FROM taxon WHERE author IS NOT NULL").fetchall()
        conn.close()
        bad = [(n, a) for n, a in rows if _re.search(r'\b(1[6-9]\d\d|20[0-2]\d)\b', a)]
        assert bad == []

    def test_brachiopoda_page_reference(self):
        conn = sqlite3.connect(_latest_pkg_db('brachiopoda'))
        rows = conn.execute(
            "SELECT name, author, year FROM taxon WHERE name IN ('Arctomeristina', 'Eurythyris') ORDER BY name").fetchall()
        conn.close()
        assert rows == [('Arctomeristina', 'AMSDEN', '1978'), ('Eurythyris', 'CLOUD', '1942')]


class TestTreatiseProfilesReview:
    """trilobita 0.3.8: fixes from the external review of profiles 2/3 (devlog 150)."""

    def _conn(self):
        return sqlite3.connect(_latest_pkg_db('trilobita'))

    def _parent_path(self, conn, profile, name, depth=2):
        tid = conn.execute("SELECT id FROM taxon WHERE name = ? AND rank = 'Genus'",
                           (name,)).fetchone()[0]
        out = []
        for _ in range(depth):
            row = conn.execute("SELECT parent_id FROM classification_edge_cache "
                               "WHERE profile_id = ? AND child_id = ?", (profile, tid)).fetchone()
            if not row:
                break
            tid = row[0]
            out.append(conn.execute("SELECT name FROM taxon WHERE id = ?", (tid,)).fetchone()[0])
        return out

    @pytest.mark.parametrize('genus,family', [
        ('Youngia', 'Cheiruridae'), ('Eoasaphus', 'Asaphidae'), ('Charchaqia', 'Asaphidae')])
    def test_uncertain_subfamily_stays_under_its_family(self, genus, family):
        """Each 'Subfamily UNCERTAIN' is its own container (was one shared taxon,
        all under Protolenidae in 1959 / Agnostidae in 1997)."""
        conn = self._conn()
        for profile in (2, 3):
            assert self._parent_path(conn, profile, genus) == ['Uncertain', family]
        conn.close()

    def test_protolenidae_has_only_protolenid_genera(self):
        conn = self._conn()
        n = conn.execute("""
            SELECT COUNT(*) FROM classification_edge_cache e
            JOIN taxon g ON g.id = e.child_id JOIN taxon u ON u.id = e.parent_id
            JOIN classification_edge_cache e2 ON e2.child_id = u.id AND e2.profile_id = 2
            JOIN taxon f ON f.id = e2.parent_id
            WHERE e.profile_id = 2 AND f.name = 'Protolenidae'
              AND g.name IN ('Youngia', 'Eoasaphus', 'Ancyropyge', 'Proetides', 'Scharyia')""").fetchone()[0]
        conn.close()
        assert n == 0

    def test_1959_redlichiida_replaced_in_1997_profile(self):
        """Redlichiida is 'comprehensive' in 1997 ch5: no 1959-only taxa remain."""
        conn = self._conn()
        left = [n for (n,) in conn.execute("""
            SELECT t.name FROM classification_edge_cache e JOIN taxon t ON t.id = e.child_id
            WHERE e.profile_id = 3 AND t.name IN ('Redlichiacea', 'Paradoxidacea',
                'Centropleurinae', 'Metadoxidinae', 'Xystridurinae', 'Daguinaspididae')""")]
        conn.close()
        assert left == []

    def test_unrecognizable_is_not_a_genus(self):
        conn = self._conn()
        assert conn.execute("SELECT COUNT(*) FROM taxon WHERE name = 'Unrecognizable' "
                            "AND rank = 'Genus'").fetchone()[0] == 0
        assert self._parent_path(conn, 2, 'Asaphelloides') == ['Unrecognizable Asaphid Genera', 'Asaphidae']
        conn.close()

    def test_1997_family_spellings_as_printed(self):
        """Treatise 1997 prints MENNERASPIDAE and CHENGKOUASPIDAE (O464, body and
        contents); profile 3 follows the book."""
        conn = self._conn()
        names = {n for (n,) in conn.execute("""
            SELECT t.name FROM classification_edge_cache e JOIN taxon t ON t.id = e.child_id
            WHERE e.profile_id = 3 AND t.rank = 'Family'""")}
        conn.close()
        assert {'Menneraspidae', 'Chengkouaspidae'} <= names

    @pytest.mark.parametrize('genus,family', [
        ('Kjerulfia', 'Callaviinae'), ('Mummaspis', 'Olenellinae'),
        ('Yunnanaspis', 'Yinitidae'), ('Formosagnostus', 'Ammagnostinae')])
    def test_regenerated_1997_placements(self, genus, family):
        conn = self._conn()
        assert self._parent_path(conn, 3, genus, depth=1) == [family]
        conn.close()

    def test_anadoxides_synonym_of_metadoxides(self):
        conn = self._conn()
        row = conn.execute("""
            SELECT o.name FROM assertion a JOIN taxon s ON s.id = a.subject_taxon_id
            JOIN taxon o ON o.id = a.object_taxon_id
            WHERE s.name = 'Anadoxides' AND a.predicate = 'SYNONYM_OF'""").fetchall()
        conn.close()
        assert ('Metadoxides',) in row


class TestTrilobitaBibliographyRepair:
    """trilobita 0.3.8: Jell & Adrain 2002 bibliography repairs (devlog 150)."""

    def _q(self, sql, params=()):
        conn = sqlite3.connect(_latest_pkg_db('trilobita'))
        rows = conn.execute(sql, params).fetchall()
        conn.close()
        return rows

    def test_no_garbled_czech_authors(self):
        assert self._q("""SELECT authors FROM reference WHERE authors LIKE '%PIBYL%'
                          OR authors LIKE '%.NAJDR%' OR authors LIKE '%˛%'
                          OR authors LIKE '%!%'""") == []

    def test_no_cross_reference_entries(self):
        assert self._q("SELECT raw_entry FROM reference WHERE raw_entry LIKE '% see %.' "
                       "AND LENGTH(raw_entry) < 40") == []

    def test_split_entries_have_titles(self):
        assert self._q("SELECT authors, year FROM reference WHERE id > 2135 "
                       "AND COALESCE(title, '') = ''") == []

    def test_pribyl_works_not_under_prentice(self):
        assert self._q("SELECT COUNT(*) FROM reference WHERE authors LIKE 'PRENTICE%'") == [(1,)]

    @pytest.mark.parametrize('genus,author,year', [
        ('Berabichia', 'GEYER', 1990), ('Asthenopsis', 'WHITEHOUSE', 1939),
        ('Scharyia', 'PŘIBYL', 1946), ('Acadoparadoxides', 'ŠNAJDR', 1957),
        ('Agnostus', 'BRONGNIART', 1822), ('Redlichia', 'COSSMANN', 1902),
        ('Kueichowia', 'LU', 1942)])
    def test_original_description_linked(self, genus, author, year):
        rows = self._q("""
            SELECT r.authors, r.year FROM taxon t
            JOIN taxon_reference x ON x.taxon_id = t.id AND x.relationship_type = 'original_description'
            JOIN reference r ON r.id = x.reference_id WHERE t.name = ?""", (genus,))
        assert len(rows) == 1 and rows[0][0].startswith(author) and rows[0][1] == year


class TestTreatise1997Synonyms:
    """trilobita 0.3.11: Treatise 1997 synonym lines as cited opinions (devlog 152)."""

    def _q(self, sql, params=()):
        conn = sqlite3.connect(_latest_pkg_db('trilobita'))
        rows = conn.execute(sql, params).fetchall()
        conn.close()
        return rows

    def _fide(self, junior, senior):
        return {r for (r,) in self._q("""
            SELECT r.authors FROM assertion a
            JOIN taxon s ON s.id = a.subject_taxon_id JOIN taxon o ON o.id = a.object_taxon_id
            JOIN reference r ON r.id = a.reference_id
            WHERE a.predicate = 'SYNONYM_OF' AND s.name = ? AND o.name = ?""", (junior, senior))}

    def test_direction_junior_to_senior(self):
        assert any(a.startswith('SHERGOLD') for a in self._fide('Battus', 'Agnostus'))
        assert self._fide('Agnostus', 'Battus') == set()

    def test_redlichiida_synonym_cited_to_ch5(self):
        assert any(a.startswith('PALMER') for a in self._fide('Mesodema', 'Redlichia'))

    def test_validity_still_from_ja2002(self):
        """Mesodema is valid in JA2002; the 1997 opinion does not change that."""
        assert self._q("SELECT is_valid FROM taxon WHERE name = 'Mesodema' "
                       "AND rank = 'Genus'") == [(1,)]

    def test_questionable_synonym(self):
        assert self._q("""
            SELECT a.assertion_status FROM assertion a
            JOIN taxon s ON s.id = a.subject_taxon_id JOIN taxon o ON o.id = a.object_taxon_id
            WHERE s.name = 'Canotagnostus' AND o.name = 'Acidusus'""") == [('questionable',)]

    def test_count(self):
        assert self._q("SELECT COUNT(*) FROM assertion a JOIN reference r ON r.id = a.reference_id "
                       "WHERE a.predicate = 'SYNONYM_OF' AND r.year = 1997 "
                       "AND r.title LIKE 'Classification of the %'") == [(113,)]


class TestTreatise1997Subgenera:
    """trilobita 0.3.12: 1997 subgenera as cited RANK_AS/PLACED_IN (devlog 153)."""

    def _q(self, sql, params=()):
        conn = sqlite3.connect(_latest_pkg_db('trilobita'))
        rows = conn.execute(sql, params).fetchall()
        conn.close()
        return rows

    def test_resserops_subgenus_of_perrector_fide_1997(self):
        rows = self._q("""
            SELECT a.predicate, COALESCE(o.name, a.value_text) FROM assertion a
            JOIN taxon t ON t.id = a.subject_taxon_id LEFT JOIN taxon o ON o.id = a.object_taxon_id
            JOIN reference r ON r.id = a.reference_id
            WHERE t.name = 'Resserops' AND r.authors LIKE 'PALMER%' AND r.year = 1997""")
        assert sorted(rows) == [('PLACED_IN', 'Perrector'), ('RANK_AS', 'Subgenus')]

    @pytest.mark.parametrize('sub,genus', [('Resserops', 'Perrector'), ('Richterops', 'Perrector'),
                                           ('Homagnostus', 'Agnostus')])
    def test_subgenus_under_genus_in_1997_profile(self, sub, genus):
        assert self._q("""
            SELECT p.name FROM classification_edge_cache e JOIN taxon t ON t.id = e.child_id
            JOIN taxon p ON p.id = e.parent_id
            WHERE e.profile_id = 3 AND t.name = ? AND t.rank = 'Genus'""", (sub,)) == [(genus,)]

    def test_default_profile_keeps_genus(self):
        assert self._q("""
            SELECT p.name FROM classification_edge_cache e JOIN taxon t ON t.id = e.child_id
            JOIN taxon p ON p.id = e.parent_id
            WHERE e.profile_id = 1 AND t.name = 'Resserops'""") == [('Saukiandidae',)]

    def test_count(self):
        assert self._q("SELECT COUNT(*) FROM assertion WHERE predicate = 'RANK_AS' "
                       "AND value_text = 'Subgenus'") == [(29,)]

    def test_unrecognizable_group_label(self):
        assert self._q("""
            SELECT p.name FROM classification_edge_cache e JOIN taxon t ON t.id = e.child_id
            JOIN taxon p ON p.id = e.parent_id
            WHERE e.profile_id = 3 AND t.name = 'Eomalungia'""") == [('Unrecognizable Redlichioid Genera',)]

    @pytest.mark.parametrize('genus,suffix', [('Eodaguinaspis', 'a'), ('Eoshumardia', 'c')])
    def test_hupe_1953_suffix(self, genus, suffix):
        assert self._q("""
            SELECT r.authors, r.year, r.year_suffix FROM taxon t
            JOIN taxon_reference x ON x.taxon_id = t.id AND x.relationship_type = 'original_description'
            JOIN reference r ON r.id = x.reference_id WHERE t.name = ?""", (genus,)) == [('HUPE, P.,', 1953, suffix)]


class TestQueryColumnsReview:
    """trilobita 0.3.13: named queries return RANK_AS values and year suffixes (devlog 154)."""

    def _run(self, query_name, params):
        conn = sqlite3.connect(_latest_pkg_db('trilobita'))
        conn.row_factory = sqlite3.Row
        sql = conn.execute("SELECT sql FROM ui_queries WHERE name = ?", (query_name,)).fetchone()[0]
        rows = [dict(r) for r in conn.execute(sql, params)]
        conn.close()
        return rows

    def _tid(self, name):
        conn = sqlite3.connect(_latest_pkg_db('trilobita'))
        tid = conn.execute("SELECT id FROM taxon WHERE name = ? AND rank = 'Genus'", (name,)).fetchone()[0]
        conn.close()
        return tid

    def test_rank_as_value_in_taxon_assertions(self):
        rows = self._run('taxon_assertions', {'taxon_id': self._tid('Resserops')})
        rank = [r for r in rows if r['predicate'] == 'RANK_AS']
        assert rank and rank[0]['value_text'] == 'Subgenus' and rank[0]['object_name'] == 'Subgenus'
        assert rank[0]['ref_year_label'] == '1997'

    @pytest.mark.parametrize('genus,label', [('Eodaguinaspis', '1953a'), ('Eoshumardia', '1953c')])
    def test_year_suffix_in_genus_bibliography(self, genus, label):
        rows = self._run('genus_bibliography', {'taxon_id': self._tid(genus)})
        orig = [r for r in rows if r['relationship_type'] == 'original_description']
        assert [(r['year_suffix'], r['year_label']) for r in orig] == [(label[-1], label)]

    def test_assertion_list_has_labels(self):
        conn = sqlite3.connect(_latest_pkg_db('trilobita'))
        sql = conn.execute("SELECT sql FROM ui_queries WHERE name = 'assertion_list'").fetchone()[0]
        cols = [d[0] for d in conn.execute(sql + " LIMIT 1").description] if 'ORDER BY' not in sql \
            else [d[0] for d in conn.execute(f"SELECT * FROM ({sql}) LIMIT 1").description]
        conn.close()
        assert {'value_text', 'ref_year_suffix', 'ref_year_label'} <= set(cols)
