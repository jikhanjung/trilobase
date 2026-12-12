# 154 — trilobita 0.3.13: 조회가 RANK_AS 값과 연도 접미사를 돌려주게

## 지적
1. 아속을 기록한 RANK_AS assertion의 계급 값이 보이지 않는다.
   - PaperMeister의 `scoda_genus`에서는 "RANK_AS None"으로 나온다.
   - `taxon_assertions` 결과에는 계급 열이 아예 없다.
2. Hupé 1953 서지 두 건의 `year_suffix`가 비어 있는 것처럼 보인다. 그래서 1953a와 1953c를 구별할 수 없다.

## 원인
두 경우 모두 값은 DB에 있었다.
- RANK_AS의 값: `assertion.value_text = 'Subgenus'`
- Hupé 1953의 접미사: reference 692는 'a', 693은 'c'

named query가 이 열들을 SELECT하지 않았다.
- `taxon_assertions`, `reference_assertions`, `assertion_list`: `value_text` 없음
- `taxon_assertions`, `assertion_list`, `genus_bibliography`: 참고문헌 `year_suffix` 없음

화면 정의에도 한계가 있었다. `suffix_key`(연도 + 접미사 표시)는 field_grid에서만 동작하고 표(linked_table, table)에서는 동작하지 않는다.

## 수정
- `taxon_assertions`, `reference_assertions`, `assertion_list`
  - `value_text` 열을 추가했다.
  - `object_name = COALESCE(대상 이름, value_text)`로 바꿨다. 이제 RANK_AS 행의 Object가 'Subgenus'로 나온다.
  - 표의 Type 라벨에 `RANK_AS: Rank`를 추가했다.
- `taxon_assertions`, `assertion_list`: `ref_year_suffix`와 `ref_year_label`('1953a')을 추가했다.
- `genus_bibliography`: `year_suffix`와 `year_label`을 추가했다.
- 화면 표의 Year 열은 이제 `*_label`을 쓴다. 숫자 열 `ref_year`와 `year`는 호환을 위해 그대로 둔다.

## 테스트
`TestQueryColumnsReview`(4개)를 추가했다. 실제 named query SQL을 실행해 값을 확인한다. 전체 221개 통과, validate 17/17.
- Resserops RANK_AS: value_text와 object_name이 'Subgenus'
- Eodaguinaspis와 Eoshumardia의 원기재: 1953a, 1953c
- assertion_list 열 이름

## 참고
- PaperMeister의 `scoda_genus` 도구가 어느 열을 읽는지는 그쪽 코드에 달려 있다.
  - `object_name`이나 `value_text`를 읽으면 'Subgenus'가 나온다.
  - 연도는 `ref_year_label` 또는 `year_label`을 써야 접미사가 붙는다.
