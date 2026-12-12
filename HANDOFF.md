# Trilobase Project Handover

**Last updated:** 2026-12-11

## Project Overview

A paleontological taxonomic database project. Started with trilobite data from Jell & Adrain (2002), now expanded to 11 invertebrate phyla via Treatise on Invertebrate Paleontology. All distributed as SCODA packages.

- **SCODA Engine** (runtime): separate repo at `/mnt/d/projects/scoda-engine` (`pip install -e /mnt/d/projects/scoda-engine[dev]`)
- **Completed Phase 1~46 details**: see [HISTORY.md](design/HISTORY.md)

## Current Status

| Item | Value |
|------|-------|
| **Trilobita** | **0.3.6** — 5,628 taxa, 8,382 assertions, 3 profiles |
| **Brachiopoda** | **0.2.7** — 5,837 taxa, 7,154 assertions, 2 profiles |
| **Graptolithina** | **0.1.3** — 624 taxa, 1,022 assertions, 3 profiles |
| **Chelicerata** | **0.1.3** — 506 taxa, 502 assertions, 1 profile |
| **Ostracoda** | **0.1.3** — 926 taxa, 924 assertions, 1 profile |
| **Bryozoa** | **0.1.0** — 1,050 taxa, 1,101 assertions, 2 profiles |
| **Coelenterata** | **0.1.0** — 1,205 taxa, 1,199 assertions, 1 profile |
| **Hexapoda** | **0.1.0** — 2,824 taxa, 2,811 assertions, 1 profile |
| **Porifera** | **0.1.0** — 2,815 taxa, 3,452 assertions, 2 profiles |
| **Echinodermata** | **0.1.0** — 1,836 taxa, 1,818 assertions, 2 profiles |
| **Mollusca** | **0.1.0** — 6,026 taxa, 7,405 assertions, 2 profiles |
| **PaleoCore** | **0.1.5** (temporal codes 중앙 관리) |
| **Paleobase** | **0.2.0** (메타 패키지, 11 bindings) |
| TSF source files | 39 (`data/sources/*.txt`) |
| SCODA packages | 13 (11 taxonomy + paleocore + paleobase) |
| Tests | 221 passing |
| Legacy canonical DB | `trilobita-canonical-0.2.6.db` (보존) |

## Database Status

**Trilobita DB (trilobita-0.3.13.db) — assertion-centric 통합 (가장 상세한 DB):**

| Table/View | Records | Description |
|------------|---------|-------------|
| taxon | 5,628 | All taxa (Class~Genus + Subfamily + placeholders) |
| assertion | 8,382 | PLACED_IN 7,305 + SYNONYM_OF 1,075 + SPELLING_OF 2 |
| reference | 2,135 | Bibliography + JA2002 + Treatise ch4/ch5 |
| classification_profile | 3 | default, treatise1959, treatise1997 |
| classification_edge_cache | 8,930 | default 5,113 / treatise1959 1,772 / treatise1997 2,045 |
| genus_formations | 4,503 | Genus-Formation many-to-many |
| genus_locations | 4,849 | Genus-Country many-to-many |
| taxon_reference | 4,173 | Taxon↔Reference FK links |
| temporal_code_mya | 73 | temporal_code → FAD/LAD Mya (PaleoCore 중앙화) |
| artifact_metadata | — | SCODA artifact metadata |
| provenance | — | Data provenance |
| schema_descriptions | — | Table/column descriptions |
| ui_display_intent | — | SCODA view type hints |
| ui_queries | 53 | Named SQL queries (diversity_by_age 추가) |
| ui_manifest | 1 | Declarative view definitions (JSON) |
| synonyms (view) | — | Backward-compat VIEW |
| v_taxonomy_tree (view) | — | edge_cache 기반 트리 뷰 |
| v_taxonomic_ranks (view) | — | edge_cache 기반 랭크 뷰 |

**신규 패키지 6개** (brachiopoda 템플릿 기반, 공통 스키마: taxon/assertion/reference/classification_profile/classification_edge_cache/temporal_code_mya + SCODA tables):

| Package | Treatise Part | Taxa | Assertions | Profiles |
|---------|--------------|------|-----------|----------|
| bryozoa 0.1.0 | Part G | 1,050 | 1,101 | 2 (1953 + Revised 1983) |
| coelenterata 0.1.0 | Part F | 1,205 | 1,199 | 1 (1956) |
| hexapoda 0.1.0 | Part R | 2,824 | 2,811 | 1 (1992) |
| porifera 0.1.0 | Part E | 2,815 | 3,452 | 2 (1955 + Revised 1972-2015) |
| echinodermata 0.1.0 | Parts S/T/U | 1,836 | 1,818 | 2 (1966-67 + Revised 2011) |
| mollusca 0.1.0 | Parts I/K/L/N | 6,026 | 7,405 | 2 (1957-71 + Supplements 1989-96) |

**Paleobase 0.2.0** — 메타 패키지 (11 taxonomy 패키지를 Life Tree에 바인딩)

**Legacy canonical DB**: `trilobita-canonical-0.2.6.db` (기존 taxonomic_ranks 기반, 보존용)

## Build Pipeline

```bash
# 전체 빌드 (DB + .scoda 패키지, 13개)
python scripts/build_all.py

# 개별 빌드 (패턴: build_{name}_db.py → db/, build_{name}_scoda.py → dist/)
python scripts/build_trilobita_db.py          # → db/trilobita-0.3.13.db
python scripts/build_brachiopoda_db.py        # → db/brachiopoda-0.2.10.db
python scripts/build_graptolithina_db.py      # → db/graptolithina-0.1.6.db
python scripts/build_chelicerata_db.py        # → db/chelicerata-0.1.4.db
python scripts/build_ostracoda_db.py          # → db/ostracoda-0.1.5.db
python scripts/build_bryozoa_db.py            # → db/bryozoa-0.1.3.db
python scripts/build_coelenterata_db.py       # → db/coelenterata-0.1.1.db
python scripts/build_hexapoda_db.py           # → db/hexapoda-0.1.1.db
python scripts/build_porifera_db.py           # → db/porifera-0.1.3.db
python scripts/build_echinodermata_db.py      # → db/echinodermata-0.1.2.db
python scripts/build_mollusca_db.py           # → db/mollusca-0.1.3.db
python scripts/build_paleocore_db.py          # → db/paleocore-0.1.6.db (원본: 직전 paleocore DB, PALEOCORE_VERSION 상수로 버전 지정)
python scripts/validate_trilobita_db.py       # → 17/17 검증 통과

# .scoda 패키지 빌드 (각 DB에 대응하는 build_{name}_scoda.py)
python scripts/build_paleobase_scoda.py       # → dist/paleobase-0.2.0.scoda (메타 패키지)
```

## History (완료된 주요 작업)

### Modular Rebuild Pipeline (P72/P73) ✅
소스 텍스트로부터 canonical DB를 한 번에 재생성하는 파이프라인. 현재 `scripts/archive/`에 보존.

### Assertion-Centric DB (P74~P80) ✅
- P74: assertion-centric 모델 구현 (taxon/assertion/reference/classification_profile)
- P76: Radial Tree 뷰
- P77: Versioned DB filename (`{name}-{version}.db`)
- P78: Treatise 1997 Import (Agnostida + Redlichiida)
- P79: Profile-Based Taxonomy Tree + Profile Selector UI
- P80: Manifest-Driven CRUD (Admin 모드에서 웹 UI CRUD)

### Treatise 1959/1997 Import ✅
- 1959 Treatise Part O: 8 orders, 13 suborders, 33 superfamilies, 142 families, 128 subfamilies, 1,014 genera
- 1997 Treatise: Agnostida + Redlichiida 분류 교체
- TXT → JSON 파이프라인 (`parse_treatise_txt.py`)

### Profile Comparison (R02) ✅
- Diff Table, Diff Tree, Side-by-Side, Morphing 애니메이션 4가지 비교 뷰
- Compound View로 통합 (sub-view 탭)
- `TreeChartInstance` 클래스 리팩토링 + 듀얼 렌더링

### Source-Driven Build (v0.2.0) ✅
- `data/sources/*.txt` 기반 단일 스크립트 빌드
- Family 이름 정규화, canonical opinions 임포트, Treatise 직접 파싱

### Trilobita 0.3.0: 이름 통합 ✅
- `trilobita-assertion` → `trilobita`로 통합, assertion-centric 모델이 메인
- `is_accepted` 컬럼 제거 → `classification_edge_cache` 기반 뷰로 전환
- 스크립트 이름 통일 (`build_trilobita_*`, `build_paleocore_*`, `build_all`)
- `_trilobita_queries.py`를 `build_trilobita_db.py`에 통합
- 60+ 레거시 스크립트 → `scripts/archive/`
- **상세**: `devlog/20260311_121_trilobase_030_rename_consolidation.md`

### P84: Tree Search + Watch ✅
- 검색 노드 복구, Watch/Unwatch, Removed Taxa 목록 구현
- **상세**: `devlog/20260311_P84_tree_search_and_watch.md`

### 설계 리뷰 문서
- **R01**: 시간에 따라 변화하는 Taxonomy 관리 — `devlog/20260302_R01_taxonomy_management.md`
- **R02**: Classification Profile 시각적 비교 — `devlog/20260302_R02_tree_diff_visualization.md`
- **R05**: Assertion DB 0.1.8 vs 0.2.0 차이 분석 — `devlog/` 참조

## Next Tasks

**Roadmap:** `devlog/20260219_P63_future_roadmap.md`

### Data Quality

- ~~T-3a: Fill temporal_code~~ ✅ (84/85 done; 1 genus has no code in source)
- ~~T-3b: ?FAMILY genera~~ ✅ 32건 잠정 배정 완료 (parent_id 연결 + `questionable` opinion)
- **T-3c: Chinese romanization hyphens (~30)** — possible Wade-Giles; **deferred**
- ~~T-5: genus_locations country_id 수정 + Formation 오정렬~~ ✅
  - country_id: 3,769건 재매핑 (77.8%), 매칭률 95%+
  - Formation 오정렬: 350건 수정 (Type 1: 8, Type 2: 36, Type 3: 306)
  - 182개 orphan formation 레코드 정리

### Structural Improvements

- ~~T-1: Expand Taxonomic Opinions~~ ✅ 68 Uncertain families 전수 해소
  - Agnostina Suborder 추가 (id=5344, Agnostida 산하)
  - Agnostida 10개 Family → Agnostina 아래로 재배치 (관례적 배정, opinion 기록)
  - FAMILY UNCERTAIN 22건 → Suborder 연결 + `incertae_sedis` opinion
  - INDET 14건 → Trilobita 연결 + `indet` opinion
  - ?FAMILY/??FAMILY 32건 → Family 연결 + `questionable` opinion
  - Current: PLACED_IN 82 + SPELLING_OF 2 = **84 opinions**
  - assertion_status: `asserted` 13 / `incertae_sedis` 23 / `indet` 14 / `questionable` 32
- ~~T-4: Merge synonyms → taxonomic_opinions~~ ✅ 1,055 SYNONYM_OF opinions migrated
  - synonyms table → backward-compat VIEW; taxon_bibliography.synonym_id → opinion_id
  - synonym_type column added to taxonomic_opinions
  - 566 fide→bibliography links (433 migration + 133 post-fix); 154 unmatched fide in notes

### UI/Manifest

- ~~genus_detail 쿼리에 synonym JOIN 추가~~ ✅ genus_synonyms 쿼리 + 매니페스트 Synonymy 섹션
- ~~tree item 및 genera_table에 is_valid 컬럼 표시~~ ✅ boolean format, Yes/No label
- ~~`create_scoda.py --with-spa` 옵션 추가~~ ✅ `--with-spa` flag로 구현
- ~~`label_map` 동적 컬럼 label 지원~~ ✅ opinion_type별 동적 헤더 변경
- ~~Hub Manifest 자동 생성~~ ✅ `.scoda` 빌드 시 `{id}-{version}.manifest.json` 자동 생성
- ~~rank_detail Children 버그 수정~~ ✅ linked_table 전환, Genus redirect 지원
- ~~ui_queries pc.* prefix 수정~~ ✅ 7개 쿼리 수정, genus_locations country_id 3,750건 데이터 복원
- ~~genus_bibliography 쿼리 추가~~ ✅ FK 기반 참고문헌 연결
- ~~synonym manifest fix~~ ✅ genus_detail synonyms sub_query 추가, synonym_list → linked_table 전환
- ~~fide matching 개선~~ ✅ et al./year suffix/initial prefix 처리 → 133건 추가 매칭 (총 566건)

### P84: Tree Search 개선 + Watch 기능 ✅

- Search Nodes, Watch 기능, Removed Taxa 목록 구현 완료
- **상세**: `devlog/20260311_P84_tree_search_and_watch.md`

### P87: Timeline 뷰 ✅

- Timeline compound view 구현 완료 (geologic / pubyear 축 모드)
- ui_queries 6개 추가 (46 → 52)
- **상세**: `devlog/20260314_123_p87_timeline_implementation.md`

### P88: Timeline Mya 슬라이더 + FAD/LAD 스냅샷 ✅

- Geologic 슬라이더: 시대 코드 기반 누적 → Mya 기반 시점 스냅샷 (16 steps, 538.8~251.9)
- Research 슬라이더: assertion reference year → genus 명명 연도(`t.year`) 누적 필터
- `temporal_code_mya` 테이블 신규 생성 (31건: PaleoCore 27 + `/` 구분 코드 4)
- UCAMB → UCAM 오타 수정 (Cyclagnostus)
- scoda-engine: 축 전환 시 빈 트리 처리 버그 수정
- **상세**: `devlog/20260314_124_p88_timeline_mya_slider.md`

### Brachiopoda v0.2.2: Temporal Code + Timeline ✅

- PDF에서 vol2 687/704 genus temporal code 자동 추출 (PyMuPDF)
- 빌드 스크립트: `|` 구분 location/temporal_code 파싱 추가
- `temporal_code_mya` 101건 + Timeline 쿼리 6개 + Timeline compound view
- 3,960/4,664 genus (84.9%)에 temporal_code 보유
- **상세**: `devlog/20260314_125_brachiobase_timeline.md`

### Graptolithina v0.1.0: 초기 빌드 ✅

- Treatise Part V (Graptolithina) 3개 에디션 기반 빌드
- 539 genera, 624 taxa, 3 classification profiles
- temporal_code_mya 50건, Timeline 기능 포함
- **상세**: `devlog/20260314_125_graptobase_v010.md`

### Chelicerata v0.1.0: 초기 빌드 ✅

- Treatise Part P (Chelicerata, 1955) — Merostomata + Arachnida
- 262 genera, 506 taxa, temporal_code 183 (70%)
- Timeline 쿼리 포함

### Ostracoda v0.1.0: 초기 빌드 ✅

- Treatise Part Q (Ostracoda, 1961)
- 782 genera, 926 taxa, temporal_code 504 (64%)
- Timeline 쿼리 포함

### TSF 소스 파일 대규모 확장 ✅

- **1차 (2026-03-15)**: 7개 Treatise 소스 추가 (Ammonoidea, Bryozoa, Cephalopoda, Coelenterata, Mollusca, Archaeocyatha/Porifera)
- **2차 (2026-03-16)**: 14개 신규 소스 파일 (Porifera vols 2-5, Mollusca Scaphopoda, Hexapoda, Bivalvia vols 1-3, Bryozoa Revised, Echinodermata vols S/T/U1/U2)
- 총 소스 파일 23 → **39개**, 신규 genera ~10,000+
- `pdf-to-taxonomy` 스킬로 PDF → TSF 자동 추출 파이프라인 구축
- **상세**: `devlog/20260315_126_tsf_expansion_new_source_files.md`, `devlog/20260316_130_tsf_mass_extraction_echinodermata_and_more.md`

### Brachiopoda v0.2.3~v0.2.6 ✅

- **v0.2.3**: Suprafamilial hierarchy fix — orphan Orders 6개를 proper Class 아래로 재배치
- **v0.2.4**: Mesozoic temporal codes 임시 패치 (33 codes 직접 추가)
- **v0.2.5**: PaleoCore 0.1.2 적용 (temporal codes 중앙화)
- **v0.2.6**: Statistics compound view 통일
- **상세**: `devlog/20260315_127_brachiobase_v023_hierarchy_fix.md`, `devlog/20260315_128_brachiobase_v024_mesozoic_temporal.md`

### PaleoCore v0.1.2~v0.1.3: Temporal Codes 중앙화 ✅

- Mesozoic (18) + Cenozoic (19) temporal codes를 PaleoCore에 중앙 관리
- 모든 taxonomy DB가 `insert_temporal_ranges()`로 자동 상속
- 분산 UNION ALL 패치 → 단일 소스 전환
- **v0.1.3**: 전 패키지 버전 동기화
- **상세**: `devlog/20260315_129_paleocore_v012_mesozoic_temporal.md`

### 전 패키지 Mesozoic Codes + Statistics View 통일 ✅

- ostracoda/chelicerata/graptolithina 0.1.0 → **0.1.2** (Mesozoic codes + Statistics view)
- trilobita 0.3.1 → **0.3.3** (Order "and" 파싱 버그 수정 + Statistics view)
- Statistics compound view: `geologic_timeline` + `pubyear_timeline` + `bar_chart` (diversity_by_age)
- **버그 수정**: "Order and Family UNCERTAIN" 파싱 시 Order "and" 생성 오류 → ~40 genera 재분류
- **상세**: `devlog/20260317_131_statistics_compound_view_and_bugfix.md`

### P89: Paleobase 메타 패키지 + 전 패키지 버전 범프 ✅

- **Paleobase**: Life Tree 기반 메타 패키지 — 11개 taxonomy 패키지를 노드에 바인딩
- **패키지명 라틴화**: artifact_id, DB 파일명을 라틴 분류명으로 통일
- **버전 범프**: trilobita 0.3.4, brachiopoda 0.2.7, graptolithina/chelicerata/ostracoda 0.1.3, paleocore 0.1.4
- **상세**: `devlog/20260318_P89_paleobase_meta_package_design.md`, `devlog/20260318_136_version_bump_all_packages.md`

### TSF 기반 신규 패키지 6개 ✅

- bryozoa (Part G), coelenterata (Part F), hexapoda (Part R), porifera (Part E), echinodermata (Parts S/T/U), mollusca (Parts I/K/L/N)
- brachiopoda 빌드 스크립트를 템플릿으로 사용
- 총 taxa ~15,756, assertions ~17,786
- Paleobase 0.2.0에 11개 바인딩으로 확장
- **상세**: `devlog/20260318_138_new_packages_from_tsf.md`

### 버그 수정: trilobita 나라별 쿼리 id 체계 혼용 (0.3.5) ✅

- `genera_by_country`, `countries_list`, `country_detail`이 `genus_locations.country_id`(pc.countries id)를 `pc.geographic_regions.id`와 조인 → 엉뚱한 나라의 속 반환 (예: South Korea → 중앙아시아 속 14건)
- `region_id` → `pc.geographic_regions` 경로로 통일 (`country_genera`와 동일). South Korea 31건, 60개국 전부 `country_genera`와 일치
- 다른 taxonomy 패키지는 지리 쿼리 없음
- **paleocore 0.1.4**: `country_detail.region_count`도 `countries.id` ↔ `geographic_regions.parent_id` 혼용 → `uid`로 연결 (China 18 → 48)
  - `build_paleocore_db.py`는 원본 테이블이 trilobita DB에서 빠져 재실행 불가 → 0.1.4 DB는 0.1.3에서 쿼리·버전만 패치
- 릴리스: `v0.3.5` 태그 (GitHub Release)
- paleocore 빌드 원본을 직전 paleocore DB로 변경 (`build_paleocore_db.py` 기본값), paleo-server를 trilobita 0.3.5 / paleocore 0.1.4로 교체 → `devlog/20261211_142_paleocore_build_source_and_deploy.md`
- **paleocore 0.1.5**: params_json 리스트 → 매핑 (엔진 0.3.10 MCP의 `'list' object is not a mapping` 해소), `v0.3.6` 릴리스 + paleo-server 배포 → `devlog/20261211_143_paleocore_params_json_mapping.md`
- **상세**: `devlog/20261211_140_country_query_region_id_fix.md`, `devlog/20261211_141_paleocore_country_detail_uid_fix.md`

### trilobita 0.3.6: JA2002 동의어·유효성·Adrain 2011 과 통합 ✅

- 동의어 줄 파싱 수정(18줄): "X or Y"는 questionable assertion 2개, 가짜 속 "either" 제거
- is_valid를 JA2002 SYNONYM_OF에서 계산 → 97속 변경. 예외 Maurotarion(nomen protectum)
- Adrain 2011 "Includes" 26건을 `adrain_2011.txt`에 기록, DB에 있는 5개 과를 profile 1에서 통합(속 71개 이동)
- 릴리스 `v0.3.7` + paleo-server 배포
- **상세**: `devlog/20261211_144_trilobita_036_synonymy_validity_family_merges.md`

### Treatise 4개 패키지: SYNONYM_OF 방향 수정 ✅

- 원본의 '= Junior' 줄이 senior SYNONYM_OF junior로 들어가던 문제 → junior SYNONYM_OF senior로 수정
- junior의 저자·연도·synonym_type 보존. 배치되지 않은 junior는 is_valid=0
- brachiopoda 0.2.8, graptolithina 0.1.4, mollusca 0.1.1, porifera 0.1.1. 공통 로직은 `scripts/treatise_synonyms.py`
- 나머지 6개 Treatise 패키지는 동의어 줄이 없지만 빌드 코드는 예전 그대로
- 릴리스 `v0.3.8` + paleo-server `/data` 교체 (재시작은 scoda-engine 세션)
- **상세**: `devlog/20261211_145_treatise_synonym_direction.md`

### 분류군 이름 정리 (scoda-engine 이름 검색 규칙) ✅

- 이름 규칙: 이름만, 라틴 문자만, 접은 형태가 같은 이름은 한 행. 10개 패키지를 다시 빌드, `TestTaxonNameRules`가 확인
- 원본 수정: 키릴 문자, OCR 억양, Kloučekia/Pflückeria 통일, 속명이 사라진 OCR 줄 주석 처리, hexapoda 헤더
- 빌드: `scripts/taxon_names.py` (약어 아속 줄, YAML/산문 줄, '?', 구두점, Uncertain 헤더, '? = X' 동의어)
- trilobita 0.3.7: 'Family X?' 아래 속은 questionable 배치
- 릴리스 `v0.3.9` + paleo-server `/data` 교체 (재시작은 scoda-engine 세션)
- **상세**: `devlog/20261211_146_taxon_name_hygiene.md`

### OCR 속명 수정 + TSF 작성 가이드 ✅ / porifera 원본 재작성 진행 중

- ostracoda 0.1.5(?Hesperidella), bryozoa 0.1.2(오타 10개): PaperMeister 세션의 PDF 대조 결과
- `docs/TSF_authoring_guide.md`, `scripts/check_tsf.py` 추가
- porifera 원본 6개 재작성은 완료됨 → 아래 #148
- **상세**: `devlog/20261211_147_ocr_genus_fixes_and_tsf_guide.md`

### porifera 0.1.3 (PDF에서 다시 만든 원본) + paleocore 0.1.6 (PRECAM) ✅

- 원본 6개를 PaperMeister 세션이 Treatise PDF에서 다시 만듦. 프로필 3개(1955 / 1972 Archaeocyatha / Revised 2003-2015, 최신판 우선)
- 속 자리의 과 이름 147 → 0, 동의어 20 → 601, 연대 코드가 있는 유효 속 1188 → 2145
- paleocore 0.1.6: PRECAM 추가
- brachiopoda 저자 칸 정리는 #149에서 완료
- 릴리스 `v0.3.10` + paleo-server `/data`에 새 파일 배치 (예전 버전 파일 삭제는 사용자 몫, 재시작은 scoda-engine 세션)
- **상세**: `devlog/20261211_148_porifera_regenerated_sources.md`

### trilobita 0.3.8 — 외부 검토 반영 ✅

- Treatise 1959/1997 프로필: 자리표시 분류군(Uncertain 등)을 부모마다 따로 만듦(전에는 하나를 공유해 Protolenidae/Agnostidae로 몰림). hybrid 범위 제거 순서 수정, Unrecognizable 처리, ch5 과 이름 철자
- 참고문헌 수리(`scripts/trilobita_references.py`): 합쳐진 항목 34건 분리, 저자 오배정 66건 바로잡음, 깨진 체코어 글자 수정, 저자+연도로 원기재 연결 → 원기재 없는 유효 속 1,340 → 212
- 0.3.9: 1997 ch4·ch5 원본을 PDF에서 다시 만들어 교체(속 162/172, 동의어 줄 87/28). 과 이름은 인쇄 표기(Menneraspidae)로 되돌림 → `devlog/20261212_151_trilobita_1997_regenerated.md`
- 0.3.10: 분리한 참고문헌의 빈 제목 수정 (v0.3.14)
- 0.3.11 (v0.3.15, 서버 운영 중): 1997 동의어 113줄을 Treatise 출처 의견으로 수록, 유효성은 JA2002 기준 유지 → `devlog/20261212_152_trilobita_treatise_synonyms.md`
- 0.3.12 (v0.3.16, 서버 운영 중): 1997 아속 29개를 RANK_AS/PLACED_IN로, Hupé 1953a/c 원기재, Unrecognizable 묶음 이름 → `devlog/20261212_153_trilobita_subgenera.md`
- 0.3.13 (v0.3.17, 서버 운영 중): 조회가 RANK_AS 값(value_text)과 연도 접미사(*_label)를 돌려줌 → `devlog/20261212_154_trilobita_query_columns.md`
- **다음**: 프로필별 동의어·유효성 → 계획 `devlog/20261212_P90_profile_scoped_synonymy.md` (profile 2/3 규칙, 엔진 search_taxa 처리 결정 필요)
- **상세**: `devlog/20261212_150_trilobita_review_fixes.md`

### Treatise 저자·연도 해석 통일 ✅

- Treatise 빌드 9개에 `parse_authority()` 적용. 이제 쪽 번호와 nom. nov.를 처리하고, 끝 쉼표를 지운다.
- brachiopoda 0.2.10(연도 687개 채움), bryozoa 0.1.3, coelenterata 0.1.1, echinodermata 0.1.2, graptolithina 0.1.6, mollusca 0.1.3
- 릴리스 `v0.3.11` + paleo-server `/data` 배치 (재시작은 scoda-engine 세션; 엔진 0.3.15는 같은 패키지 중 최고 버전만 사용)
- **상세**: `devlog/20261211_149_authority_parsing.md`

### Taxonomy Management (R01 로드맵)

- **Phase A: 최소 구조 보강** — `assertion.effective_year`, `reference.scope_type`, taxon opinion history UI
- **Phase B: Revision Package** — 논문 단위 assertion 일괄 import/review/accept 워크플로우
- **Phase C: Layered Profile** — profile layer 스택 + working classification

## Open Issues

- **Hub 인덱스 정지**: scoda-engine `Docs + Hub Pages` workflow가 비활성으로 자동 중지(2026-06-16 이후) → Hub에는 아직 trilobita 0.3.4 / paleocore 0.1.3
- **1 unlinked synonym**: Szechuanella (syn 960) — preocc., not replaced (normal per NOTE 8)
- **257 parent_id NULL**: all invalid genera (normal) — valid genera **0건** (전수 해소)
- **1 valid genus without temporal_code**: Dignagnostus — no code in source (T-3a complete)
- **~30 Chinese romanization hyphens**: possible Wade-Giles notation, deferred (T-3c)
- Taxa without Location/Formation are all invalid taxa (normal)

## CI/CD

GitHub Actions workflows in `.github/workflows/`:

| Workflow | Trigger | Action |
|----------|---------|--------|
| `ci.yml` | push/PR to main | pytest 자동 실행 |
| `release.yml` | tag `v*.*.*` push | pytest → .scoda 빌드 → Hub Manifest 생성 → GitHub Release |
| `manual-release.yml` | workflow_dispatch | 수동 릴리스 (동일 파이프라인, hub manifest 포함) |
| `docs.yml` | push to main (docs/) | MkDocs 문서 사이트 빌드 → GitHub Pages 배포 |

**릴리스 방법:**
```bash
python scripts/build_trilobita_db.py    # DB 빌드
python scripts/validate_trilobita_db.py # 검증
python scripts/build_trilobita_scoda.py # .scoda 패키지 빌드
git add db/trilobita-0.3.5.db && git commit -m "release: v0.3.5"
git tag v0.3.5
git push origin main --tags
```

**주의:** scoda-engine 레포가 public이어야 CI에서 clone 가능 (private이면 deploy key/PAT 설정 필요)

## File Structure

```
trilobase/                                 # Domain data, scripts, and tests only
├── .github/workflows/                    # CI/CD (ci.yml, release.yml, manual-release.yml, docs.yml)
├── CLAUDE.md
├── HANDOFF.md                            # Current status + remaining tasks (this file)
├── CHANGELOG.md                          # Trilobita package changelog
├── CHANGELOG_paleocore.md                # PaleoCore package changelog
├── pytest.ini                             # pytest config (testpaths=tests)
├── requirements.txt                       # scoda-engine dependency
├── db/                                    # Canonical DBs (git tracked, versioned filenames)
│   ├── trilobita-0.3.13.db                # ★ Trilobita (assertion-centric)
│   ├── brachiopoda-0.2.10.db             # Brachiopoda
│   ├── graptolithina-0.1.6.db           # Graptolithina
│   ├── chelicerata-0.1.4.db             # Chelicerata
│   ├── ostracoda-0.1.5.db               # Ostracoda
│   ├── bryozoa-0.1.3.db                 # Bryozoa (신규)
│   ├── coelenterata-0.1.1.db            # Coelenterata (신규)
│   ├── hexapoda-0.1.1.db                # Hexapoda (신규)
│   ├── porifera-0.1.3.db                # Porifera (신규)
│   ├── echinodermata-0.1.2.db           # Echinodermata (신규)
│   ├── mollusca-0.1.3.db                # Mollusca (신규)
│   ├── paleocore-0.1.6.db              # PaleoCore reference DB
│   └── trilobita-canonical-0.2.6.db      # Legacy canonical DB (보존용)
├── dist/                                  # Build artifacts (gitignored)
│   ├── {package}-{ver}.scoda             # 13 .scoda packages
│   ├── *-{ver}.manifest.json             # Hub Manifest (SHA-256, 메타데이터)
│   └── *_overlay.db                      # Overlay DBs
├── data/                                  # Source data files
│   ├── sources/                          # ★ assertion DB 빌드 소스 (*.txt)
│   ├── trilobite_genus_list.txt          # Cleaned genus list (canonical version)
│   ├── trilobite_family_list.txt
│   ├── adrain2011.txt
│   ├── mcp_tools_trilobase.json          # MCP tool definitions
│   └── *.pdf                             # Reference PDFs
├── data/
│   ├── paleobase_bindings.json          # Paleobase 메타 패키지 바인딩 정의
│   └── ...
├── scripts/                               # ★ 활성 빌드 스크립트
│   ├── build_{taxon}_db.py               # 각 패키지 DB 빌드 (×11)
│   ├── build_{taxon}_scoda.py            # 각 패키지 .scoda 빌드 (×11)
│   ├── build_paleocore_db.py             # PaleoCore DB → db/
│   ├── build_paleocore_scoda.py          # paleocore.scoda → dist/
│   ├── build_paleobase_scoda.py          # paleobase.scoda (메타 패키지) → dist/
│   ├── validate_trilobita_db.py          # DB 검증 (17 checks)
│   ├── build_all.py                      # 전체 빌드 (DB + .scoda, 13개)
│   ├── db_path.py                        # DB 경로 헬퍼 (find_trilobita_db 등)
│   └── archive/                          # 레거시 스크립트 보관
├── tests/
│   ├── conftest.py                       # Shared fixtures
│   └── test_trilobase.py                # Trilobase domain tests (221)
├── vendor/                               # Third-party reference data
├── design/                               # Design & concept documents
├── docs/                                 # MkDocs documentation site (EN/KO)
│   ├── canonical_vs_assertion.md         # 두 DB 구조 비교 설명
│   ├── source_data_guide.md              # 소스 데이터 작성 가이드
│   ├── PDF_SOURCE_STATUS.md              # Treatise PDF/TSF/SCODA 현황표
│   └── Taxonomic Source Format Specification v0.1.md  # TSF 사양서
└── devlog/                               # 작업 기록

scoda-engine/                              # Separate repo: /mnt/d/projects/scoda-engine
├── pyproject.toml                         # pip install -e ".[dev]"
├── scoda_engine/                          # SCODA runtime package
│   ├── scoda_package.py, app.py, mcp_server.py, gui.py, serve.py
│   ├── entity_schema.py, crud_engine.py   # P80: manifest-driven CRUD
│   ├── templates/, static/
├── tests/                                 # Runtime tests (218 + 27 CRUD)
└── scripts/                               # build.py, release.py, etc.
```

## Test Status

### Trilobase (this repo)

| File | Tests | Status |
|------|-------|--------|
| `tests/test_trilobase.py` | 221 | ✅ Passing |

### scoda-engine (separate repo)

| File | Tests | Status |
|------|-------|--------|
| `tests/test_runtime.py` | 218 | ✅ Passing |
| `tests/test_crud.py` | 27 | ✅ Passing |
| `tests/test_mcp.py` | 6 | ✅ 1 / ⚠ 5 (requires .scoda in CWD) |
| `tests/test_mcp_basic.py` | 1 | ✅ Passing |

**How to run:**
```bash
# Trilobase
pip install -e /mnt/d/projects/scoda-engine[dev]
pytest tests/

# scoda-engine
cd /mnt/d/projects/scoda-engine
pip install -e ".[dev]"
pytest tests/
```

**pytest config (`pytest.ini`):**
- `testpaths = tests` — test directory
- `asyncio_mode = auto` — auto-detect async tests
- `asyncio_default_fixture_loop_scope = function` — isolated event loops

## DB Schema

### Trilobita DB (trilobita-0.3.13.db)

```sql
-- taxon: 5,628 records — all taxa (Class~Genus + Subfamily + placeholders)
taxon (
    id, name, rank, author, year, year_suffix,
    type_species, type_species_author, formation, location, family,
    temporal_code, is_valid, notes, raw_entry, created_at
)

-- assertion: 8,382 records — PLACED_IN 7,305 + SYNONYM_OF 1,075 + SPELLING_OF 2
assertion (
    id, subject_taxon_id, predicate, object_taxon_id, value_text,
    reference_id, assertion_status, curation_confidence,
    synonym_type, notes, created_at
)

-- reference: 2,135 records
reference (id, authors, year, year_suffix, title, journal, volume, pages,
           publisher, city, editors, book_title, reference_type, raw_entry)

-- classification_profile: 3 records (default, treatise1959, treatise1997)
classification_profile (id, name, description, created_at)

-- classification_edge_cache: 8,930 records
classification_edge_cache (profile_id, taxon_id, parent_taxon_id)

-- genus_formations: 4,503 records
genus_formations (id, genus_id, formation_id, is_type_locality, notes)

-- genus_locations: 4,849 records
genus_locations (id, genus_id, country_id, region, is_type_locality, notes)

-- taxon_reference: 4,173 records
taxon_reference (id, taxon_id, reference_id, relationship_type,
                 assertion_id, match_confidence, match_method, notes, created_at)

-- temporal_code_mya: 73 records — temporal_code → FAD/LAD Mya 매핑 (PaleoCore 중앙화)
temporal_code_mya (code, fad_mya, lad_mya)

-- Views
synonyms         -- backward-compat VIEW over assertion WHERE predicate='SYNONYM_OF'
v_taxonomy_tree  -- edge_cache 기반 트리 뷰
v_taxonomic_ranks -- edge_cache 기반 랭크 뷰

-- SCODA tables
artifact_metadata, provenance, schema_descriptions,
ui_display_intent, ui_queries (53), ui_manifest (1)
```

**SQLite ATTACH usage (3-DB):**
```python
conn = sqlite3.connect('db/trilobita-0.3.13.db')
conn.execute("ATTACH DATABASE 'dist/trilobita_overlay.db' AS overlay")
conn.execute("ATTACH DATABASE 'db/paleocore-0.1.6.db' AS pc")
```

## Notes

- `data/sources/*.txt`가 assertion DB 빌드의 정규 소스 (현재 39개 파일)
- `db/trilobita-0.3.13.db`가 현재 메인 DB (`scripts/db_path.py:find_trilobita_db()`로 resolve)
- `data/paleobase_bindings.json`이 Paleobase 메타 패키지 바인딩 정의
- `db/trilobita-canonical-0.2.6.db`는 이전 canonical DB (taxonomic_ranks 기반, 보존용)
- `temporal_code_mya`는 PaleoCore에서 중앙 관리 → 각 DB 빌드 시 자동 삽입
- TSF (Taxonomic Source Format) 사양: `docs/Taxonomic Source Format Specification v0.1.md`
- Treatise PDF 현황: `docs/PDF_SOURCE_STATUS.md`
- Original PDF reference: Jell & Adrain (2002)
