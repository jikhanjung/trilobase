# 142: paleocore 빌드 원본 정리 + paleo-server 패키지 교체

**날짜:** 2026-12-11

## 1. paleocore 빌드 스크립트

### 문제
`build_paleocore_db.py`는 기본적으로 최신 trilobita DB를 원본으로 읽는다. 그런데 원본 테이블 7개
(countries, geographic_regions, cow_states, country_cow_mapping, formations, ics_chronostrat,
temporal_ics_mapping)는 paleocore를 분리한 뒤(Phase 34, 2026-02)로 trilobita/trilobase DB에 없다.
git 이력의 trilobase DB에서도 확인했다. 그래서 기본값으로 실행하면 실패했다.
지금 이 테이블들은 이전 버전 paleocore DB에만 있다.

### 수정
- 기본 `--source`: 최신 `db/paleocore-*.db`. 직전 paleocore DB를 원본으로 삼아 한 단계씩 올린다.
- 기본 `--output`: `db/paleocore-{PALEOCORE_VERSION}.db`. `PALEOCORE_VERSION` 상수는 `artifact_metadata.version`에도 쓴다.
- 같은 버전을 제자리에서 다시 빌드하면 원본을 임시 복사본에서 읽는다(출력 파일을 지우기 때문).
- docstring에 원본 데이터 위치와 raw 재생성을 하지 않는 이유를 적었다.

### 검증
기본 실행(0.1.4 제자리)과 `--source db/paleocore-0.1.3.db` 모두 게시된 0.1.4와 전 테이블이 같다(생성 시각 제외). 테스트 121 passing.

### 원본 데이터 (모두 저장소 안)
| 데이터 | 위치 | 출처 |
|---|---|---|
| 나라·지역·지층 이름 | `data/trilobite_genus_list.txt` | Jell & Adrain 2002 |
| COW 국가 체계 | `vendor/cow/v2024/States2024/statelist2024.csv` | Correlates of War State System Membership v2024 |
| ICS 연대표 | `vendor/ics/gts2020/chart.ttl` | ICS GTS 2020 (URL은 vendor README) |

`scripts/archive/pipeline/`에 raw 데이터에서 처음부터 만드는 경로가 있지만 쓰지 않는다.
- trilobita `genus_locations`/`genus_formations`가 paleocore id를 직접 가리키는데, 새로 만들면 id가 바뀔 수 있다.
- 그 뒤에 적용한 수정(uid 부여, ISO 코드, 나라 정리, 지층 메타데이터)이 빠져 있다.

## 2. paleo-server 교체

- 서버: Docker 컨테이너 `scoda-server`(image 0.3.10). compose 파일은 `scoda-engine/deploy/docker-compose.yml`, 데이터는 `scoda-data` 볼륨의 `/data`.
- v0.3.5 Release 자산(`trilobita-0.3.5.scoda`, `paleocore-0.1.4.scoda`)을 받아 manifest sha256을 확인한 뒤 `/data`에 넣었다.
  옛 `trilobita-0.3.4.scoda`, `paleocore-0.1.3.scoda`는 지웠다(백업: `~/backups/scoda-server-20261211/data/`, 라이브와 sha256 일치 확인). 그 뒤 컨테이너를 재시작했다.
- overlay DB는 그대로 두었다(annotation 0건, canonical_version만 기록).
- MCP 확인: trilobita 0.3.5, paleocore 0.1.4 로드. `genera_by_country("South Korea")` → 31건.

## 남은 문제
- **Hub 인덱스 미갱신**: scoda-engine의 `Docs + Hub Pages` workflow가 GitHub 비활성으로 자동 중지되어
  `scoda-hub-index.json`이 2026-06-16에 멈춰 있다(trilobita 0.3.4, paleocore 0.1.3).
  다시 생성하면 trilobita와 paleocore만 바뀐다(미리보기로 확인).
  hub sync는 버전을 내리거나 파일을 지우지 않으므로 서버의 수동 교체는 유지된다.
- **paleocore 파라미터 쿼리 MCP 오류(기존 문제)**: paleocore `ui_queries.params_json`이 리스트(`["id"]`)인데
  엔진은 매핑(`{"id": "integer"}`)을 기대한다. 그래서 `country_detail`, `formation_detail` 등이
  `TypeError: 'list' object is not a mapping`으로 실패한다. 0.1.3에서도 같았다.
