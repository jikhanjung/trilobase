# 141: paleocore country_detail region_count id 혼용 수정 (0.1.4)

**날짜:** 2026-12-11

## 문제

paleocore `country_detail`의 쿼리는 다음과 같았다.

    (SELECT COUNT(*) FROM geographic_regions WHERE parent_id = c.id AND level = 'region') as region_count
    FROM countries c WHERE c.id = :id

`c.id`는 `countries`의 id이고 `parent_id`는 `geographic_regions`의 id다. 두 id 체계가 달라서 엉뚱한 나라의 지역 수가 나왔다.
#140에서 고친 trilobita 버그와 같은 종류다. 두 테이블에 모두 있는 나라 이름 55개는 모두 id가 서로 다르다.

## 수정

두 테이블에 공통으로 있는 `uid`(ISO 3166-1 또는 fp_v1)로 연결한다.

    (SELECT COUNT(*) FROM geographic_regions r
     JOIN geographic_regions g ON r.parent_id = g.id
     WHERE g.uid = c.uid AND g.level = 'country' AND r.level = 'region') as region_count

- 정규화된 나라 60개는 모두 `countries.uid`와 일치한다. `geographic_regions`에서 NULL이 아닌 uid 중 중복은 없다.
- 예: China 18 → 48, Canada 2 → 24, USA 24 → 46, South Korea 2 → 6.
- `countries`에 원본 표기로만 남은 항목(Guangxi, Devon 등)은 `geographic_regions`의 country와 짝이 없어 region_count가 0이다.

## 빌드 방식 (주의)

`build_paleocore_db.py`는 trilobita DB의 원본 테이블(countries, geographic_regions 등)을 읽어 paleocore를 만든다.
그런데 이 테이블들이 지금의 trilobita DB에는 없어서 스크립트를 다시 실행할 수 없다.
그래서 `db/paleocore-0.1.4.db`는 `paleocore-0.1.3.db`를 복사해 다음 세 가지만 바꿨다.
- `ui_queries.country_detail` SQL
- `artifact_metadata.version` = 0.1.4
- `artifact_metadata.created_at` = 2026-12-11

스크립트의 SQL도 같이 고쳐 두었다. 스크립트 안의 버전은 이미 0.1.4로 올라가 있었지만 DB는 빌드된 적이 없었다.

`country_regions`(#6)의 `:country_id`는 `geographic_regions` id를 받는다. manifest에서는 쓰이지 않아서 그대로 두었다.

## 테스트

`TestPaleocoreCountryDetailRegionCount`를 추가했다. uid로 짝이 맞는 나라마다 region_count를 대조하고, China가 48인지 확인한다. 전체 121 passing.

## 산출물

- `db/paleocore-0.1.4.db`, `dist/paleocore-0.1.4.scoda`
- release workflow 순서대로 13개 패키지를 로컬에서 모두 빌드해 확인했다.
