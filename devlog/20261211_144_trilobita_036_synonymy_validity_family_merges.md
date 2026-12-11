# 144: trilobita 0.3.6 — JA2002 동의어 파싱, 속 유효성, Adrain 2011 과 통합

**날짜:** 2026-12-11

## 계기

PaperMeister 세션이 위키를 trilobita 0.3.5와 원문(J&A 2002 doc 5065, Adrain 2011 doc 10162)에 대조하다가 4건을 보고했다.

| 보고 | 판정 |
|---|---|
| Quadraticephalus 철자(cc) | doc 5065 OCR 오류. 다른 사본 doc 10806과 현대 문헌 모두 단일 c. **철자는 유지** |
| Quadraticephalus 유효성 | **오류**. SYNONYM_OF Changia가 있는데 is_valid=1. 같은 모순이 97속 |
| Peratagnostus 상위 동의어 | **미결**(아래 참고) |
| Innitagnostus 동의어 | **오류**. 동의어 줄 파싱 문제(18줄) |
| profile 1의 Saukiidae | **누락**. Adrain 2011 "Includes" 주석이 반영되지 않음 |

## 수정

### 1. 동의어 줄 파싱 (`parse_synonym_text`)
이전에는 `^(\S+)\s*\(([^)]+)\)$`에 맞지 않는 줄에서 첫 단어만 상위 동의어로 쓰고 note를 버렸다.
- `X (=Z) (note)`: note 보존, `=Z`는 notes에 덧붙임(14줄)
- `X or Y (note)`, `either X or Y (note)`: 둘 다 SYNONYM_OF로 기록, `assertion_status = questionable`
  - Innitagnostus → Agnostus / Micragnostus
  - Mauraspis → Koneprusia / Isoprusia (이전에는 가짜 속 "either"가 만들어졌음 → 제거)
- Callavalonia(`Cephalacanthus LAPWORTH ... (j.o.s.)`): note를 보존
- 결과: JA2002 SYNONYM_OF 중 notes가 빈 것 0건

### 2. 속 유효성 (`derive_genus_validity`)
`is_valid`는 옛 canonical DB에서 그대로 복사한 값이었다. JA2002 SYNONYM_OF가 있는데도 유효로 남은 속이 97개였다.
- JA2002 SYNONYM_OF가 있는 속은 무효로 한다. 유효 → 무효 방향으로만 바꾼다.
- 예외 `VALIDITY_EXCEPTIONS`: **Maurotarion** — JA2002 NOTE 5에 따르면 Goniopleura는 nomen oblitum으로 억제되고 Maurotarion은 nomen protectum이다(ICZN Art. 23.9).
- **Goniopleura**: 같은 NOTE 5에 따라 무효.
- Hsuaspis는 "see NOTE 6"이 붙어 있지만, p.141 목록 "Estaingia (=Hsuaspis …)"에 따라 동의어 → 무효.
- 결과: 97속 변경(96 + Goniopleura). 예: Quadraticephalus, Hsuaspis, Homotelus.

### 3. Adrain 2011 과 통합
- `adrain_2011.txt`의 선임 과 아래에 `= Junior (includes, fide ADRAIN, 2011, note N)` 26줄을 추가했다(주석 6–43).
  방향은 Treatise와 같다(아래 줄이 하위 이름). JA2002 파일과는 방향이 반대이며, 헤더 notes에 적어 두었다.
- DB에 있는 하위 과 5개만 SYNONYM_OF로 연결했다(ref Adrain 2011). DB에 없는 21개는 만들지 않고 건너뛰었다.

| 하위 과 | 선임 과 | profile 1 속 |
|---|---|---|
| Saukiidae | Dikelocephalidae | 32 |
| Pagodiidae | Leiostegiidae | 19 |
| Pilekiidae | Cheiruridae | 17 |
| Bohemillidae | Cyclopygidae | 2 |
| Scutelluidae | Styginidae | 1 |

- `apply_family_merges`: profile 1에서 하위 과의 자식을 선임 과로 옮기고(71개), 하위 과 자체는 트리에서 뺀다. Order Uncertain의 과 수는 68 → 63.
- Treatise profile(2, 3)은 그대로 둔다.
- 주석 9의 Phillipsinellidae("seems likely also to be ingroup")는 단정이 아니어서 넣지 않았다.

## 0.3.5 → 0.3.6 차이
- taxon 5628 → 5627("either" 제거). is_valid 97건 변경.
- assertion 8382 → 8383(PLACED_IN 7300, SYNONYM_OF 1081, SPELLING_OF 2).
- profile 1 edge -76 / +71. profile 2, 3은 변화 없음.
- `validate_trilobita_db.py` 17/17, 테스트 129 passing(`TestJA2002SynonymyAndAdrainMerges` 6개 추가, 기대값 2개 갱신).

## Peratagnostus의 상위 동의어 — 현재 데이터 유지 (해결)
J&A 2002 p.93의 doc 5065 OCR은 "Phalagnostus"로 읽었지만, PaperMeister 세션이 **페이지 이미지**를 직접 확인했다.
세 사본 모두 **"j.s.s. of Phaldagnostus, fide SHERGOLD, 1982"**이다. 따라서 현재 데이터가 원문과 같다.
- 처음에는 Lee & Choi 1995의 Shergold(1982) 해석(Phalagnostus형 표본 = Peratagnostus meraspid)을 근거로 Phalagnostus 쪽을 추정했으나, 원문 이미지와 다르므로 철회한다.
- Phalagnostus HOWELL, 1955(Agnostidae, MCAM)와 Phaldagnostus IVSHIN in KHALFIN, 1960(Agnostina family uncertain, UCAM)은 서로 다른 속이다. DB의 저자와 연도도 맞다.
- 참고(데이터 변경 없음):
  - J&A 안에서 p.151 과 목록은 "Peratagnostus (=Monaxagnostus), Phaldagnostus"를 따로 나열해 p.93과 어긋난다. profile 1은 p.93 항목을 따른다.
  - Treatise 1997(Shergold & Laurie)은 Peratagnostus를 유효 속(Spinagnostidae)으로 보고 Phaldagnostus를 판별 불가로 본다. 이는 profile 3(treatise1997)에 이미 반영되어 있다(Peratagnostus → Spinagnostinae).

## 릴리스 및 배포
- 태그 `v0.3.7`로 GitHub Release를 만들었다(trilobita 0.3.6, paleocore 0.1.5).
- paleo-server: Release 자산의 sha256을 확인한 뒤 `trilobita-0.3.5.scoda`를 0.3.6으로 바꾸고 컨테이너를 재시작했다.
  - 0.3.5 백업: `~/backups/scoda-server-20261211/data/`
  - overlay의 annotation은 0건
- MCP 확인: trilobita 0.3.6 로드, `genera_by_country("South Korea")` → 31건.
