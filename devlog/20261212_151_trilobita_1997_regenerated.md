# 151 — trilobita 0.3.9: Treatise 1997 ch4·ch5 원본 재작성

## 배경
#150에서 확인했듯이 1997 ch5 원본은 불완전했다. 속 167개에 동의어 줄이 하나도 없었고, Resserops·Anadoxides 등이 빠져 있었다. PaperMeister 세션에 ch4와 ch5를 PDF에서 다시 만들어 달라고 부탁했다.

## 원본 (PaperMeister 세션 작업)
- 출처: Treatise Part O Revised vol. 1 (PaperMeister doc 8766). ch4는 O331–O403, ch5는 O404–O482.
- 이름·저자·모식종은 PDF 텍스트 층에서 가져왔다.
  - 텍스트 층은 일부 쪽에서 단 순서가 섞여 있다.
  - 그래서 텍스트 층과 OCR 배치가 다른 곳은 모두 쪽 이미지나 책의 배열 순서로 확인했다. 확인한 쪽: O358, O381, O388, O409, O414, O416, O423, O444, O449, O456, O470.
- 속 이름은 책의 색인과 대조했다.
- 분포와 연대는 넣지 않았다. 단이 섞여 있어 줄마다 확인할 수 없고, trilobita 빌드도 읽지 않는다.
- 아속은 주석 줄로 두었다. 빌드는 속만 만든다.
- nomina nuda, 기각된 속, Eodiscoidea에서 제외된 속도 주석으로 두었고 배치하지 않았다.

| | 이전 | 새 원본 |
|---|---|---|
| ch4 속 / 동의어 줄 | 131 / 0 | 162 / 87 |
| ch5 속 / 동의어 줄 | 167 / 0 | 172 / 28 |

## 검토 항목에 대한 결과
- **Resserops**: 이 책에서는 Perrector의 아속이다(Resseropinae, O456). 그래서 1997 프로필에 Resserops 속은 없다. Perrector가 Resseropinae 아래에 있다.
- **Anadoxides**: Metadoxides 아래의 동의어 줄이다(Metadoxididae).
- **Xystridura**: 이 권은 다루지 않는다("Xystriduridae (ÖPIK, 1975b) are not included…", O429). 1997 프로필에 없다.
- **철자**: 본문 제목과 목차(O464)가 모두 MENNERASPIDAE, CHENGKOUASPIDAE로 인쇄되어 있다.
  - #150에서 "-ididae"로 고친 것은 다른 사본(doc 8701)의 목차 OCR에 근거했고, 틀렸다.
  - 외부 검토의 6번 지적도 같은 이유로 틀렸다. 인쇄 표기로 되돌렸다.
- **Unrecognizable Redlichioid Genera**: Redlichioidea 아래 `Family Unrecognizable`로 두었다. 같은 상과의 `Family UNCERTAIN`과 합쳐지지 않게 하려는 것이다.

## 원본에서 바뀐 배치와 철자 (쪽에서 확인)
- Kjerulfia: Holmiinae → Callaviinae
- Mummaspis: Biceratopsinae → Olenellinae
- Yunnanaspis, Yunnanaspidella: Mayiellidae → Yinitidae
- Formosagnostus: Agnostinae → Ammagnostinae
- Iofgia → Iolgia, Tsunyidiscus/Tsunyidiscidae → Tsunydiscus/Tsunydiscidae
- Phaldagnostus와 Phalagnostus를 서로 다른 속으로 둘 다 두었다. Euagnostus, Acadoparadoxides, Profallotaspis를 추가했다.

## 결과
- profile 3의 Redlichiida 속은 172개, Agnostida 속은 162개다. 새 원본의 속 줄 수와 같다.
- 1959 분류군은 남아 있지 않다.
- PLACED_IN은 7313에서 7317로 늘었다.
- tests 202개 통과, validate 17/17.

## 남은 일
- **Treatise 동의어**: trilobita 빌드는 Treatise 원본의 동의어 줄(= …)을 읽기만 하고 assertion으로 넣지 않는다. 1959도 마찬가지다. 지금 보이는 동의어는 모두 JA2002에서 온 것이다.
  - 1997 원본에 동의어 115줄이 생겼으니, 넣을지 정해야 한다.
  - 넣으면 동의어 조회와 유효성 판단에 영향을 준다. 출처별로 표시하는 방식을 먼저 정해야 한다.

## 릴리스 및 배포
- 태그 `v0.3.13`의 GitHub Release 작업이 성공했다. 받은 파일의 sha256이 manifest와 일치했다.
- paleo-server `/data`에 trilobita-0.3.9.scoda를 넣었다. 서버에서 다시 잰 sha256도 일치했다.
- `/data`에는 0.3.7과 0.3.8도 남아 있다. 엔진 0.3.15는 가장 높은 버전만 쓴다. 0.3.7의 백업은 `~/backups/scoda-server-20261212-v0312/data/`에 있다.
- 컨테이너 재시작은 아직 하지 않았다. 맡아 온 scoda-engine 세션이 실행 중이 아니어서, 사용자 결정을 기다린다.

## 재시작 및 확인 (2026-12-12)
- 사용자 승인을 받아 이 세션에서 `docker restart scoda-server`를 실행했다. 컨테이너는 healthy 상태로 올라왔다.
- 엔진 로그: 0.3.7과 0.3.8은 버전이 낮아 무시했고 0.3.9를 불러왔다.
- MCP 조회 결과:
  - Youngia: profile 2와 3 모두 Cheiruridae > Uncertain
  - Scharyia: 원기재 PŘIBYL 1946
  - genera_by_country("South Korea"): 31건

## 0.3.10
- 확인 중에 버그를 하나 찾았다. 저자로 시작하는 분리 항목은 연도 뒤 마침표를 건너뛰지 않아 제목이 비었다(분리 항목 34건 중 24건).
- `_title_from()`을 고치고 테스트를 추가했다. 전체 203개 통과.
- 사용자 요청으로 `v0.3.14`로 릴리스했다. Release 작업 성공, sha256 일치.
- 서버 `/data`에 넣고 `docker restart scoda-server`로 재시작했다. healthy 상태이고, 엔진은 0.3.9를 무시하고 0.3.10을 불러왔다.
- 확인: Scharyia의 원기재 제목이 "O n(kolika nov+h trilobitov+ch rodech…"로 나온다. 원본 PDF 추출에서 이미 깨진 글자다.
