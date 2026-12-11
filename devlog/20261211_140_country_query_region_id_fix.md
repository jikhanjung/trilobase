# 140: trilobita 나라별 쿼리 id 체계 혼용 수정 (0.3.5)

**날짜:** 2026-12-11

## 증상

운영 MCP(엔진 0.3.10, trilobita-0.3.4 + paleocore 0.1.3)에서
`genera_by_country(country_name="South Korea")`가 14건을 반환했는데 모두
중앙아시아 속(Tadjikia, Pscemiaspis 등)이었다.

## 원인

`genus_locations`에는 id 체계가 다른 두 열이 있다.

| 열 | 가리키는 테이블 | South Korea | Korea |
|----|----------------|-------------|-------|
| `country_id` | `pc.countries` (원본 표기, 비정규화) | 48 | 99 |
| `region_id` | `pc.geographic_regions` (정규화) | 45 | 26 |

아래 세 쿼리가 `gl.country_id`를 `pc.geographic_regions.id`와 맞추고 있었다.

- `genera_by_country`: `JOIN pc.geographic_regions c ON gl.country_id = c.id`
- `countries_list`, `country_detail`: `WHERE gl.country_id = gr.id OR gl.region_id IN (...)`

`country_genera`, `country_regions`, `region_*`는 이미 `region_id` 경로를 쓰고 있어 정상이었다.

## 수정 (`scripts/build_trilobita_db.py`)

- `countries_list`, `country_detail`: `gl.country_id = gr.id` → `gl.region_id = gr.id`
- `genera_by_country`: 결과 칸(id, name, author, year, region)은 유지하고, `region_id` → `geographic_regions`로 조인한 뒤
  나라 이름을 country 레벨 이름 또는 region 레벨의 부모 이름과 비교. `SELECT DISTINCT` 추가.
- `ASSERTION_VERSION` 0.3.4 → 0.3.5

0.3.4 → 0.3.5 사이의 DB 차이는 `ui_queries`의 세 행뿐이다. 다른 테이블의 행 수와 edge cache는 모두 같다.

## 검증

| 나라 | 이전 genera_by_country | 이전 countries_list | 수정 후 (세 쿼리 공통) |
|------|------------------|--------------------|------------------|
| South Korea | 14 | — (detail 24) | 31 |
| China | 121 | — | 1,070 |
| Afghanistan | — | 314 | 11 |
| Argentina | — | 1,171 | 125 |

- 60개국 전부에서 `genera_by_country`, `country_detail.taxa_count`, `countries_list.taxa_count`가 `country_genera`와 일치한다.
- `validate_trilobita_db.py`: 17/17 통과

## 테스트

`TestCountryQueriesUseRegionId` 3개 추가 (117 → 120 passing):
- 세 쿼리에 `gl.country_id`가 없는지 확인
- 60개국 전부에서 세 쿼리를 `country_genera`와 대조
- South Korea 31건, Coreanocephalus 포함, Tadjikia 제외

`tests/conftest.py` fixture의 `countries_list`/`country_detail` SQL도 같은 방식으로 수정했다.

## 다른 패키지 점검

- brachiopoda, graptolithina 등 다른 taxonomy 패키지 10개의 `ui_queries`에는 지리 관련 쿼리가 없다.
- **paleocore**: `country_detail`이 `countries.id`(c.id)로 `geographic_regions.parent_id`를 세어
  `region_count`를 계산하던 같은 종류의 혼용이 있었다. 이름이 겹치는 55개국은 모두 두 테이블의 id가 다르다.
  → devlog #141에서 수정 (paleocore 0.1.4).

## 빌드 산출물

- `db/trilobita-0.3.5.db`, `db/trilobita-0.3.5.manifest.json`
- `dist/trilobita-0.3.5.scoda` (의존성: paleocore >=0.1.1,<0.2.0)
- 사용자 승인 후 `v0.3.5` 태그로 GitHub Release 게시 (paleocore 0.1.4와 함께).
