# 143: paleocore params_json 매핑 형식으로 변경 (0.1.5)

**날짜:** 2026-12-11

## 문제

paleo-server MCP(엔진 0.3.10)에서 paleocore의 파라미터가 있는 쿼리 8개가 모두 실패했다.

    TypeError: 'list' object is not a mapping

- 대상: country_regions, country_cow_info, temporal_ics_mapping_list, country_detail, formation_detail,
  chronostrat_detail, temporal_range_detail, temporal_range_ics_mappings
- 원인: paleocore `ui_queries.params_json`이 리스트(`["id"]`)인데, 엔진 0.3.10의
  `mcp_server._execute_named_query_internal`은 `{**db_params, **params}`로 합친다.
  trilobita는 처음부터 매핑(`{"country_id": "integer"}`)을 썼다.
- 0.1.3부터 있던 문제다(#142에서 발견).

## 수정

- `build_paleocore_db.py`: params_json 8개를 이름 -> 타입 매핑으로 바꿨다(`id`/`country_id` → integer, `temporal_code` → text).
- `PALEOCORE_VERSION` 0.1.4 → 0.1.5
- #142에서 바꾼 기본 흐름으로 빌드했다(원본 `db/paleocore-0.1.4.db`). 0.1.4와 달라진 것은 params_json과 version뿐이다.

## 검증

- 운영 컨테이너 안에서 엔진 0.3.10 코드로 실행했다.
  - 0.1.4: 같은 TypeError가 재현된다.
  - 0.1.5: 8개 모두 정상이다. China `country_detail.region_count`는 48.
- `TestQueryParamsJsonIsMapping`: paleocore와 trilobita의 params_json이 모두 JSON 객체인지 확인한다. 전체 123 passing.

## 참고

scoda-engine 작업 트리에는 리스트와 매핑을 모두 받는 엔진 쪽 수정이 커밋되지 않은 채 있다(다른 세션 작업).
패키지 쪽 수정은 그 엔진이 배포되기 전에도 동작한다.

## 릴리스 및 배포

- `v0.3.6` 태그로 GitHub Release를 만들었다(paleocore 0.1.5, trilobita 0.3.5는 그대로).
- paleo-server: Release 자산의 sha256을 확인한 뒤 `paleocore-0.1.4.scoda`를 `0.1.5`로 바꾸고 컨테이너를 재시작했다.
  0.1.4 백업은 `~/backups/scoda-server-20261211/data/`에 있다.
- MCP 확인:
  - paleocore `country_detail(id=3)` → China, region_count 48
  - paleocore `temporal_ics_mapping_list(LCAM)` → 2건
  - trilobita `country_detail(45)` → South Korea, taxa_count 31
- Hub 인덱스는 여전히 멈춰 있다(#142 참고).
