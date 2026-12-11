# 148 — porifera 0.1.3: PDF에서 다시 만든 원본, 프로필 분리 / paleocore 0.1.6

## 배경
사용자 지적: porifera의 TSF 원본은 애초에 잘못 만들어졌다. 검사 결과도 그랬다.
- 2004 vol3: 속 1,238개에 Family 줄 52개, 지질시대 코드 거의 없음
- 2015 vol5: 속 301개에 과 3개
- 1972: 과·상과 이름 197개가 속 줄에 있음

`docs/TSF_authoring_guide.md`와 `scripts/check_tsf.py`(#147)를 기준으로, PaperMeister 세션에 원본 6개를 다시 만들어 달라고 했다. 결과물은 `data/sources/_regen/`으로 받아 검토한 뒤 교체했다.

## 원본 (PaperMeister 세션 작업)
| 원본 | 방법 | 속 | 과 | 동의어 줄 |
|---|---|---|---|---|
| 1955 (Part E) | 텍스트 층 + OCR, 색인 대조 | 863 | 155 | 128 |
| 1972 Archaeocyatha | OCR(텍스트 층은 대조용), 색인 대조 | 287 | 111 | 48 |
| 2003 vol2 | 분류 요약(13–14쪽), 쪽 이미지 확인 | – | – | – |
| 2004 vol3 | OCR(텍스트 층 없음), 색인·연대표 대조, 미확인 이름 약 290개는 쪽 이미지 확인 | 1273 | 197 | 315 |
| 2015 vol4 | 텍스트 층, 색인 대조 | 391 | 64 | 22 |
| 2015 vol5 | 텍스트 층, 색인 대조 | 460 | 159 | 148 |

- 모두 check_tsf ERROR 0이다.
- WARN은 Blastinoidea 하나뿐이다. 실제 속이다.

## 빌드 변경 (`build_porifera_db.py`)
- **분류 프로필을 3개로 나눴다**: Treatise 1955 / Treatise Archaeocyatha 1972 / Treatise Revised 2003-2015.
  - 프로필 하나에서 속은 부모를 하나만 가지고(`classification_edge_cache` PK), 먼저 처리된 원본이 이긴다.
  - 1972와 2015 vol5에 함께 나오는 고배류 속 166개 중 97개가 소속이 달랐다. 한 프로필에 두면 1972 배치가 이겼다.
- **Revised 프로필은 최신판을 먼저 처리한다**(2015 vol5 → vol4 → 2004 vol3 → 2003 vol2).
  - 2004와 2015의 배치가 다른 속이 49개다. 예: Girtyocoelia는 2004에서 Girtyocoeliidae, 2015에서 Enoplocoeliinae.
  - 2015가 해면 분류를 개정했으므로 2015가 이기게 했다.
  - 그 결과 2015의 상위 체계(목을 아강 없이 Demospongiae 바로 아래에 둠)도 우선한다.
- **강 이름 통일**: 2003/2004의 `Class DEMOSPONGEA`를 `DEMOSPONGIAE`로 바꿨다. 원래 인쇄 표기는 주석으로 남겼다.
- **연대 코드**: `MCRET-UCRET` → `CRET`, `PLEIS` → `PLEI`. paleocore에 MCRET/PLEIS가 없다. 수정한 줄에 주석을 남겼다.
- **저자·연도 해석**: `taxon_names.parse_authority()`
  - `DELAUB., 1955, nom. nov. pro Asteroderma SCHRAM., 1901`는 (`DELAUB.`, `1955`)가 된다. 이전에는 대체된 이름의 연도 1901이 들어갔다.
  - 연도 뒤의 쪽 번호는 버린다.
  - 지금은 porifera에만 적용했다.

## paleocore 0.1.6
- `temporal_ranges`에 PRECAM(Precambrian, 4567–538.8 Ma)을 추가했다.
  - id 71로 맨 끝에 붙였다. 기존 id는 바뀌지 않는다.
- `temporal_ics_mapping`에 PRECAM → Precambrian(ics 160, exact)을 추가했다.
- 나머지 테이블의 행 수는 0.1.5와 같다.
- PRECAM을 쓰는 속: Sinospongia, Palaeophragmodictya, Atikokania, Misracyathus.

## 결과 (porifera 0.1.2 → 0.1.3)
| | 0.1.2 | 0.1.3 |
|---|---|---|
| 유효 속 | 2303 | 2172 |
| 과 | 307 | 483 |
| 속 자리의 과·아과 이름 | 147 | 0 |
| SYNONYM_OF | 20 | 601 |
| Mya로 바뀌는 연대 코드가 있는 유효 속 | 1188 | 2145 |
| 연도 없는 유효 속 | 8 | 1 |
| 부모 없는 유효 속 | – | 0 |

유효 속이 줄어든 이유
- 잡음과 상위 분류군 이름이 빠졌다.
- 의문명(nomina dubia)과 책이 "Excluded"로 적은 분류군이 빠졌다.
- 동의어로 옮겨진 이름이 있다.

## check_tsf.py
paleocore(최신 db)에 정의되지 않은 연대 코드를 WARN으로 알린다.

## 테스트
`TestPoriferaRegenerated`(6개)를 추가했다. 전체 169개가 통과한다.
- 프로필 3개
- 최신판 우선(Girtyocoelia)
- 속 자리의 과 이름 0
- Valhalla 1955
- 모든 연대 코드가 Mya로 바뀜
- Demospongiae

## 남은 일
- brachiopoda 속 약 700개의 저자 칸에 연도와 쪽 번호가 들어가고 year가 비어 있다(`AMSDEN, 1978, p. 33`). `parse_authority()`를 다른 Treatise 빌드에도 적용하면 해결된다.
- `data/sources/_regen/`은 PaperMeister 세션이 넘겨준 작업본이다. 커밋하지 않는다.

## 릴리스 및 배포
- 태그 `v0.3.10`, GitHub Release 작업 성공. 포함 패키지: porifera 0.1.3, paleocore 0.1.6, ostracoda 0.1.5, bryozoa 0.1.2.
- paleo-server `/data`에 새 파일 4개를 넣었다. 릴리스 자산과 sha256이 일치한다.
- 예전 파일과 overlay는 `~/backups/scoda-server-20261211-v0310/data/`에 백업했다. user_annotations는 모두 0건.
- 예전 버전 4개(porifera-0.1.2, paleocore-0.1.5, ostracoda-0.1.4, bryozoa-0.1.1)는 Claude Code 안전 검사가 삭제를 막아 아직 `/data`에 남아 있다. 사용자가 지우기로 했다.
- 컨테이너 재시작은 scoda-engine 세션이 맡는다.
