# P90 — 프로필별 동의어·유효성 (계획)

## 문제
assertion 구조에서 프로필은 "어느 출처의 assertion을 채택하는가"다. 그런데 지금 프로필별로 계산되는 것은 PLACED_IN뿐이다.

| 대상 | 지금 | 프로필별인가 |
|---|---|---|
| 상위 분류 | `classification_edge_cache (profile_id, child_id, parent_id)` | 예 |
| 유효성 | `taxon.is_valid` 단일 값. JA2002 동의어로 빌드 때 결정 | 아니오 |
| 동의어 | `synonyms` 뷰, `genus_synonyms`, 엔진 `search_taxa`. 모든 SYNONYM_OF를 표시 | 아니오 |

결과:
- 1997 프로필에서도 Mesodema는 유효하다. 1997 Treatise는 Redlichia의 동의어로 본다.
- 반대로 JA2002가 동의어로 본 이름은, 1997이 유효로 보아도 무효로 표시된다.

## 목표
- 프로필마다 각 속의 유효 여부와, 무효라면 상위 이름이 정해진다.
- 그 프로필을 볼 때 목록, 지도, 다양성 그래프, 검색이 그 판단을 따른다.

## 안
### 1. DB: 프로필별 동의어 캐시
```sql
CREATE TABLE classification_synonymy_cache (
    profile_id INTEGER NOT NULL REFERENCES classification_profile(id),
    taxon_id   INTEGER NOT NULL REFERENCES taxon(id),
    is_valid   INTEGER NOT NULL,
    senior_id  INTEGER REFERENCES taxon(id),   -- 무효일 때
    assertion_id INTEGER REFERENCES assertion(id),
    PRIMARY KEY (profile_id, taxon_id)
);
```
- **profile 1 (JA2002 + Adrain 2011)**: 지금의 `is_valid`와 같다. 회귀 기준으로 삼는다.
- **profile 2 (treatise1959)**: 1959 원본에는 동의어 줄이 없다.
  - 선택지 a: 이 프로필에 배치된 속은 모두 유효로 본다.
  - 선택지 b: JA2002 판단을 빌린다.
  - **정해야 함.** 1959 원본에 동의어를 넣는 방법도 있다(PaperMeister 세션 작업).
- **profile 3 (treatise1997 hybrid)**: comprehensive 범위(Agnostida, Redlichiida) 안에서는 1997 동의어로 정한다. 범위 밖에서는 profile 2 규칙을 따른다.
- 규칙은 `classification_profile.rule_json`에 `"synonymy": {...}`로 적는다. 예: 출처 우선순위, 범위.
- `taxon.is_valid`는 기본 프로필 값으로 남긴다. 기존 조회와 다른 패키지와의 호환을 위해서다.

### 2. 조회 (trilobita ui_queries)
`is_valid`를 쓰는 조회 13개가 있다.
- family_genera, genera_list, valid_genera_list, reference_genera
- formation_genera, country_genera, region_genera, chronostrat_genera, genera_by_period
- radial_tree_nodes, diversity_by_age, taxonomy_tree_by_geologic, taxonomy_tree_by_pubyear

바꿀 내용:
- 위 조회는 `COALESCE(sc.is_valid, t.is_valid)`(LEFT JOIN cache ON profile_id = COALESCE(:profile_id, 1))로 바꾼다.
- `genus_synonyms`에 프로필 조건을 넣는다. 또는 "이 프로필에서 채택" 표시 열을 추가한다.

### 3. 엔진 (scoda-engine, 별도 저장소)
- `search_taxa`의 `is_valid`, `synonym_of`, `synonyms`는 지금 프로필을 모른다.
- 선택지 a: profile 인자를 추가한다.
- 선택지 b: 기본 프로필만 쓴다고 명시한다.
- TAXON_SEARCH 규약 문서도 고쳐야 한다. **scoda-engine 세션과 합의가 필요하다.**

### 4. 다른 Treatise 패키지
brachiopoda, graptolithina, mollusca, porifera도 프로필이 여러 개다. 그런데 `is_valid`가 하나뿐이고, 이 값은 "어느 원본에서도 배치되지 않은 동의어 = 무효"로 정해진다(#145).
- trilobita에서 방식이 정해지면 같은 캐시를 공용 모듈로 옮긴다.

## 순서
1. 결정:
   - profile 2와 3의 범위 밖 규칙
   - 엔진 search_taxa를 어떻게 할지
2. trilobita에 캐시와 빌드를 넣는다. profile 1이 지금 `is_valid`와 같은지 테스트로 확인한다.
3. 13개 조회를 프로필 인식으로 바꾼다. profile 3에서 Mesodema가 무효로 나오는지 테스트한다.
4. 엔진 쪽 작업(scoda-engine 세션).
5. 다른 Treatise 패키지에 확장한다.

## 범위 밖
- 종 수준 동의어
- 1959 원본에 동의어 줄을 새로 넣는 일(별도 PaperMeister 작업)
