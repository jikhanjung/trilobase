# 150 — trilobita 0.3.8: 외부 검토 반영 (Treatise 프로필, 참고문헌)

## 배경
trilobita의 profile 2(treatise1959)와 profile 3(treatise1997)에 대해 외부 검토 6건이 들어왔다.
1. 1959 Protolenidae와 UNCERTAIN에 다른 목의 속이 들어 있다.
2. 1997 Agnostidae/Agnostida UNCERTAIN에 다른 목의 속 38개가 들어 있다.
3. 1997 프로필에 1959 Redlichiida 분류군이 남아 있다.
4. "Unrecognizable"이 과나 속으로 들어가 있다.
5. 참고문헌에 빠진 항목과 깨진 글자가 있다.
6. 과 이름 철자 오류.

6건 모두 실제 문제였다. 원인과 수정은 아래와 같다.

## 원인과 수정

### 1·2. 자리표시 분류군 공유
- **원인**:
  - 1959 원본은 바르게 되어 있다. 예를 들어 Youngia는 Cheiruridae의 "Subfamily UNCERTAIN" 아래에 있다.
  - 빌드가 "Subfamily UNCERTAIN"을 (이름, 계급)당 taxon 하나로 합쳤다.
  - 그런데 한 프로필에서 taxon은 부모를 하나만 가진다. 그래서 그 노드의 부모가 처음 나온 위치로 고정되었다. 1959에서는 Protolenidae, 1997에서는 ch4의 Agnostidae다.
- **수정**:
  - `process_source_treatise()`가 자리표시 분류군(Uncertain / Unrecognizable / Indet / "Order and family uncertain")을 (이름, 계급, 부모)마다 따로 만든다.
  - 부모는 이름으로 찾지 않는다. 같은 원본에서 바로 앞에 나온 그 줄의 taxon을 쓴다.
- JA2002의 "Family UNCERTAIN"(id 224)은 기본 프로필 전용으로 남겼다. 표기만 "Uncertain"(placeholder)으로 바꿨다.
- 이 변경으로 PLACED_IN이 7300에서 7313으로 늘었다. 전에는 공유 노드의 두 번째 이후 배치가 버려졌다.

### 3. comprehensive 범위 제거 순서
- **원인**:
  - 1997 범위 안의 1959 분류군을 지우는 코드가 두 단계로 되어 있다. 첫째, 1997에 나오는 분류군의 1959 연결을 지운다. 둘째, Redlichiida부터 내려가며 1959에만 있는 것을 지운다.
  - 첫 단계에서 Redlichiina 등의 연결이 끊긴다. 그래서 둘째 단계가 Redlichiacea, Paradoxidacea, Centropleurinae, Metadoxidinae, Xystridurinae, Daguinaspididae에 닿지 못했다.
- **수정**: 두 단계의 순서를 바꿨다. 이제 1959 하위 트리를 먼저 지운다.
- **남은 문제**: 1997 ch5 원본이 불완전하다. 속 줄이 167개뿐이고 동의어 줄이 없다. Resserops(Resseropinae, O454), Anadoxides(Metadoxides의 동의어, O459), Xystridura가 빠져 있다.
  - 그래서 이 속들은 지금 1997 프로필에서 빠진다. 1959의 잘못된 자리에 남지는 않는다.
  - PaperMeister 세션에 ch4와 ch5를 PDF에서 다시 만들어 달라고 부탁했다(→ `data/sources/_regen/`).

### 4. Unrecognizable
- 1959 "Unrecognizable Asaphid Genera"는 `Subfamily Unrecognizable`(Asaphidae 아래)로 바꿨다.
- 1959 "Unrecognizable Genera"는 `Order Unrecognizable`(Trilobita 아래)로 바꿨다.
- 원래 인쇄 표기는 두 경우 모두 주석으로 남겼다.
- ch5 "Family Unrecognizable Redlichioid Genera"는 Redlichioidea 아래의 placeholder가 된다.

### 6. 철자
ch5의 `Menneraspidae`를 `Menneraspididae`로(Treatise 1997 목차 p. 464), `Chengkouaspidae`를 `Chengkouaspididae`로 고쳤다.

### 5. 참고문헌 (`scripts/trilobita_references.py`)
정규 DB의 bibliography는 PDF에서 뽑은 `data/Jell_and_Adrain_2002_Literature_Cited.txt`를 해석해 만든 것이다. 손상은 네 가지였다.
- **앞 항목에 합쳐진 항목**: 같은 저자의 다음 저작은 연도로만 시작한다. 그런데 "1990.Die"(공백 없음)나 "1939,"(쉼표)로 시작하면 앞 항목에 붙었다. GEYER 1990, WHITEHOUSE 1939 등이 이렇게 사라졌다.
- **저자 오배정**: 글자가 깨진 저자 줄("PIBYL, A. 1946.")을 새 항목으로 인식하지 못했다. 그래서 그 뒤의 연도만 있는 줄들이 앞 저자에게 붙었다.
  - PŘIBYL의 저작이 PRENTICE로 들어갔다(23건).
  - ŠNAJDR의 저작이 SLOCUM으로 들어갔다(25건).
  - VANĚK의 저작이 VACCARI로, McCOY의 저작이 MAURER로, KLOUČEK의 저작이 KING으로 들어갔다.
- **깨진 체코어 글자**: Ř는 `\x02` 또는 빠짐, Š는 `.` 또는 `°`, Ě는 `˛`, Č는 `!`로 바뀌었다.
- **연도 미인식**: "BRONGNIART, A.1822"처럼 연도를 읽지 못한 항목이 있었다.

빌드에 추가한 단계(정규 DB 복사 뒤 실행):
1. 저자 칸의 깨진 글자를 대응표로 고친다(참고문헌과 taxon 저자 모두). 체코어 제목은 손상이 심해 그대로 두었다.
2. Literature Cited 파일을 순서대로 읽으며 저자를 이어받아 각 항목을 대조한다.
   - 두 줄로 나뉜 저자 목록은 합친다.
   - "CHAO see ZHAO." 같은 상호참조 접두어는 제거한다.
   - 앞 항목에 붙은 항목은 분리한다(34건).
   - 다른 저자 아래 들어간 항목은 저자를 바로잡는다(66건).
   - 상호참조만 있던 항목은 삭제한다(12건).
3. 연도가 비어 있던 항목 5건을 채운다.
4. 원기재가 연결되지 않은 속을 저자 성과 연도로 연결한다.
   - 후보가 하나일 때만 연결한다.
   - "X in Y et al."은 실제 수록된 저작 Y et al.과 맞춘다.
   - 연도 접미사(a, b…)가 있으면 그것까지 맞춘다.
   - 연결된 속은 1,359개다. 1,329개는 confidence medium이다.
   - 30개는 연도 범위 항목(ANGELIN 1851-1878 등)에 연결했고 confidence low로 표시했다.
   - 원기재가 없는 유효 속: 1,340 → 212.
- `validate_trilobita_db.py`의 taxon_reference 개수 검사는 정규 DB에서 복사한 4,173건만 센다. 이번에 빌드가 추가한 연결은 제외한다.

참고: ANGELIN 항목은 원본에 "1851-1878"(Palaeontologia Scandinavica 전체)로 한 항목뿐이다. 1854년 속들은 이 항목에 low로 연결된다. Pars 2(1854)를 따로 두려면 서지를 새로 입력해야 한다.

## 결과 (trilobita 0.3.7 → 0.3.8)
| | 0.3.7 | 0.3.8 |
|---|---|---|
| 1959 Protolenidae 아래 다른 목의 속 | 있음 | 0 |
| 1997 Agnostidae 아래 다른 목의 속 | 38 | 0 |
| 1997 프로필의 1959 Redlichiida 분류군 | 남음 | 0 |
| 속 "Unrecognizable" | 1 | 0 |
| 참고문헌 | 2,135 | 2,157 |
| 원기재 없는 유효 속 | 1,340 | 212 |

## 테스트
TestTreatiseProfilesReview(9개)와 TestTrilobitaBibliographyRepair(10개)를 추가했다. 전체 197개 통과, validate 17/17.

## 남은 일
- PaperMeister 세션이 1997 ch4·ch5 원본을 다시 만들면 교체하고, trilobita 0.3.9로 내보낸다.

## 릴리스 및 배포
- 태그 `v0.3.12`, GitHub Release 작업 성공. 받은 파일의 sha256이 manifest와 일치했다.
- paleo-server `/data`에 trilobita-0.3.8.scoda를 넣었다. 서버에서 다시 잰 sha256도 일치했다.
- 0.3.7과 overlay는 `~/backups/scoda-server-20261212-v0312/data/`에 백업했다. annotation은 0건이다.
- 재시작은 scoda-engine 세션이 맡는다.
