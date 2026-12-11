# 147 — OCR 속명 수정(ostracoda, bryozoa)과 TSF 작성 가이드

## PDF 원문 대조
#146에서 남은 의심 줄을 PaperMeister 세션에 대조해 달라고 요청했다. 그 세션이 Treatise 쪽 이미지와 책 색인으로 확인했다.

| 대상 | 결과 | 조치 |
|---|---|---|
| ostracoda `Jla QPIK, 1937` | `?Hesperidella ÖPIK, 1937 [*P. esthonica BONNEMA, 1909]`, M.Ord. Baltoscandia (Q147/Q149) | 수정 → ostracoda 0.1.5 |
| bryozoa 1983 오타 10개 | Arthrostylus, Osburnostylus, Bactropora, Megacanthopora, Pachydictya, Eurydictya, Trigonodictya, Streblotrypella, Goldfussitrypa, Trepocryptopora. Ogbinopora와 Klaucena는 원래 철자가 맞음 | 수정 → bryozoa 0.1.2 (taxa 1043 → 1037, 중복이 합쳐짐) |
| archaeocyatha 1972 주석 처리한 7줄 | 6줄은 "[See X]" 상호 참조나 인용 조각, 1줄은 Galinaecyathus KONYUSHKOV … 1964 [*G. lebedensis] (E58) | porifera 원본 재작성에 포함 |
| porifera 2015 vol4 `Le Maitre, 1935` | 종 Stylothalamia columnaris (LE MAITRE, 1935)의 저자 | porifera 원본 재작성에 포함 |

bryozoa 오류는 체계적이지 않고 드문드문 있다. PDF 536–539쪽과 605–618쪽에 몰려 있다. 전체를 점검하려면 원본의 속명을 책 색인과 대조하는 방법을 권한다.

## TSF 작성 가이드와 검사 스크립트
- `docs/TSF_authoring_guide.md`
  - 빌드가 실제로 요구하는 형식: 랭크 키워드, 부모 결정 방식, 지질시대 코드 칸
  - 이름 규칙과 OCR 오류 유형
  - 완료 기준과 지금까지 발견된 잘못
- `scripts/check_tsf.py`: 헤더, 과 머리줄 누락, 속 자리의 과 이름, 지질시대 코드 누락, 이름 규칙, 산문 줄, 들여쓰기를 검사한다.
- 전체 원본에 돌린 결과, 오류가 있는 원본은 다음과 같다.

| 원본 | 오류 |
|---|---|
| archaeocyatha 1972 | 128 |
| mollusca 1960, scaphopoda 1989 | 각 31 |
| echinodermata 2011 | 27 |
| porifera 2015 vol5 | 26 |
| porifera 2004 vol3 | 17 |
| bryozoa 1983 | 14 |
| treatise_1959 | 1441 (대부분 탭 들여쓰기) |

## porifera 원본 재작성 요청
사용자의 요청으로 porifera 패키지 원본 6개를 PDF에서 다시 만들어 달라고 PaperMeister 세션에 부탁했다.
- 우선순위: 2004 vol3 → 2015 vol5 → 1972 → 2015 vol4 → 2003 vol2(분류 개요 확인) → 1955(표본 확인)
- 결과물은 `data/sources/_regen/`에 받는다. 검토한 뒤 교체한다.

## 테스트
163개 통과.
