# 152 — trilobita 0.3.11: Treatise 1997 동의어 수록, 이번 검토 작업 정리

## 동의어 수록 (0.3.11)
- **원본**: 다시 만든 1997 원본(#151)에는 책의 `[= …]`가 동의어 줄로 들어 있다. ch4에 87줄, ch5에 28줄이다. 형식은 유효 이름 아래에 `= Junior AUTHOR, YEAR`이다.
- **이전 상태**: trilobita 빌드는 Treatise 원본의 동의어 줄을 읽기만 하고 버렸다. 1959 원본에는 동의어 줄이 아예 없다.
- **해석 방향**: 줄을 `treatise_synonyms.parse_treatise_synonym()`으로 읽는다(#145에서 다른 Treatise 패키지에 쓴 것). 그리고 `junior SYNONYM_OF senior`로 넣는다.
  - trilobita 자체의 `parse_synonym_text()`는 JA2002 형식(동의어 쪽 줄에 상위 이름이 적힘)용이다. 이것으로 읽으면 방향이 뒤집혀 Agnostus가 Battus의 동의어가 된다.
- **출처와 표시**:
  - reference_id는 ch4 또는 ch5 참고문헌이다.
  - `(questionable)`이 붙은 줄은 `assertion_status = questionable`로 넣는다.
  - `(originally X (Y))`와 `(of subgenus Y)`는 notes에 남긴다.
  - `~` 줄은 SPELLING_OF로 넣는다.
- **수록 결과**: 113줄을 넣었다. DB에 없는 이름 2줄(Danagouia, 오기 Astenaspis)은 건너뛰었고, 새 taxon은 만들지 않는다.
- **유효성 영향 없음**: 유효성은 JA2002 동의어로 먼저 정해진다(step 5). Treatise 원본은 그 뒤에 읽는다. 그래서 유효 속 4,200개와 기본 프로필은 그대로다.

### JA2002와 비교
| 구분 | 줄 수 |
|---|---|
| JA2002와 같은 관계 (같은 쌍에 출처 하나 추가) | 90 |
| JA2002는 다른 속의 동의어로 봄 (예: Canotagnostus: 1997 Acidusus, JA2002 Ptychagnostus) | 17 |
| JA2002는 유효 속으로 봄 (Mesodema, Dongshania, Phanoptes, Pseudophalacroma, Fremontia) | 5 |
| 철자 차이 (Minusella/Minusinella, Astenaspis~) | 2 |
| DB에 없는 이름 (Danagouia) | 1 |

- 17줄 중 Tsunydiscus 동의어 3줄은 의견 차이가 아니다. JA2002가 같은 속을 Tsunyidiscus로 적어서 다른 속처럼 보인다.
- 화면에서 보이는 방식:
  - 엔진 `search_taxa`는 같은 쌍을 한 번만 보여 준다.
  - 상세 화면의 동의어 목록(`genus_synonyms`)은 출처마다 한 줄씩 보여 준다(fide 저자·연도).

### 한계 → P90
assertion 구조이지만, 지금 프로필별로 달라지는 것은 PLACED_IN(`classification_edge_cache`)뿐이다.
- `taxon.is_valid`는 값이 하나이고, JA2002로 정해진다.
- 동의어 조회와 검색은 프로필을 가리지 않는다.

그래서 1997 동의어는 어느 프로필에서나 출처가 붙은 의견으로 보이지만, 1997 프로필에서도 유효성을 바꾸지 않는다. 프로필별 동의어와 유효성은 `devlog/20261212_P90_profile_scoped_synonymy.md`에서 계획한다.

### 테스트
`TestTreatise1997Synonyms`(5개)를 추가했다. 전체 208개 통과, validate 17/17.
- 방향
- ch5 출처
- Mesodema 유효성 유지
- questionable
- 수록 개수

## 릴리스 및 배포
- 사용자 요청으로 `v0.3.15`로 릴리스했다. Release 작업 성공, sha256 일치.
- 서버 `/data`에 넣고 `docker restart scoda-server`로 재시작했다. 상태는 healthy이고, 엔진은 0.3.10을 무시하고 0.3.11을 불러왔다.
- 확인: `search_taxa("Mesodema")`
  - `is_valid` 1 (JA2002)
  - `synonym_of` Redlichia (1997)

## 이번 검토 작업 정리 (2026-12-12, #150–#152)
외부 검토 6건이 출발점이었다(trilobita profile 2·3, 참고문헌).

| 버전 | 릴리스 | 내용 |
|---|---|---|
| 0.3.8 | v0.3.12 | 자리표시 분류군을 부모별로 만듦, hybrid 범위 제거 순서 수정, Unrecognizable 처리, 참고문헌 수리(분리 34, 저자 교정 66, 체코어 글자, 원기재 연결 1,359 → 원기재 없는 유효 속 1,340 → 212) |
| 0.3.9 | v0.3.13 | PaperMeister 세션이 1997 ch4·ch5 원본을 PDF에서 다시 만듦(속 162/172), 과 이름은 인쇄 표기로 되돌림 |
| 0.3.10 | v0.3.14 | 분리한 참고문헌 24건의 빈 제목 수정 |
| 0.3.11 | v0.3.15 | 1997 동의어 113줄을 출처 의견으로 수록 |

검토 지적에 대한 결론:
1. 지적이 맞았다. 원인은 자리표시 분류군 공유(빌드)였고, 0.3.8에서 고쳤다.
2. 지적이 맞았다. 원인은 1번과 같고, 0.3.8에서 고쳤다.
3. 지적이 맞았다. 원인은 범위 제거 순서(빌드)와 불완전한 ch5 원본이었고, 0.3.8과 0.3.9에서 고쳤다.
   - Resserops는 이 책에서 Perrector의 아속이고, Xystridura는 이 책이 다루지 않는다. 그래서 둘 다 1997 프로필에 없다.
   - Anadoxides는 1997에서도 Metadoxides의 동의어다.
4. 지적이 맞았고, 0.3.8에서 고쳤다.
5. 지적이 맞았다. 원인은 정규 DB의 서지 해석 오류였고, 0.3.8과 0.3.10에서 고쳤다.
6. **지적이 틀렸다.** Treatise 1997은 본문과 목차(O464) 모두 Menneraspidae, Chengkouaspidae로 인쇄했다.
   - 0.3.8의 수정은 다른 사본(doc 8701)의 목차 OCR에 근거한 실수였다.
   - 0.3.9에서 인쇄 표기로 되돌렸다.

서버: paleo-server는 trilobita 0.3.11(v0.3.15)로 운영 중이다. 이번 세션에서 사용자 승인을 받고 `docker restart scoda-server`로 재시작했다.
