# 146 — 분류군 이름 정리 (scoda-engine 이름 검색 규칙)

## 배경
scoda-engine 0.3.14에 패키지 공통 이름 검색이 들어간다(MCP `search_taxa`, `GET /api/{pkg}/taxa/search`). 규칙은 scoda-engine `docs/TAXON_SEARCH.md`에 있다.

패키지 쪽 요구는 세 가지다.
- `taxon.name`에는 이름만 넣는다. 저자, 괄호, 약어, 파서 잔여물이 섞이면 안 된다.
- 라틴 문자만 쓴다.
- 접은 형태(대소문자·억양 무시)가 같은 이름은 한 행만 둔다.

점검 결과 9개 패키지에서 규칙 위반이 나왔다. 정리 과정에서 chelicerata에서도 1건이 더 나와 모두 10개 패키지를 고쳤다.

## 원본 수정
수정한 줄마다 바로 위나 그 자리에 `#` 주석으로 원래 내용을 남겼다.

| 원본 | 수정 |
|---|---|
| treatise_brachiopoda_2002_vol4 / 2006_vol5 | 키릴 문자가 섞인 토큰 12개를 라틴 문자로 바꿈. 그중 2개는 철자 자체를 바로잡음: HEBETOECHIИНАЕ → HEBETOECHIINAE, PIАРОRHYNCHIINAE → PIARORHYNCHIINAE(Р가 R을 뜻함) |
| treatise_ammonoidea_1957 | OCR 억양 제거: Acanthopleurocerátas → Acanthopleuroceras, SPHAEROCÉRATIDAE → SPHAEROCERATIDAE |
| treatise_ammonoidea_1957 | Pflückeria → Pfluckeria. 1996년판 표기를 따랐다(ICZN 제27조: 분음 부호 없음) |
| treatise_1959 (trilobita) | Kloučekia → Kloucekia. JA2002 표기를 따랐다 |
| treatise_archaeocyatha_revised_1972 | 속명이 OCR로 사라진 7줄(`Ko`, `In`, `See`로 시작)을 주석 처리 |
| treatise_porifera_revised_2015_vol4 | `Le Maitre, 1935` 줄을 주석 처리. `Class And Orde`는 `Class UNCERTAIN`으로 바꿈 |
| treatise_ostracoda_1961 | 산문 줄("The Kloedenellocopina are…")을 주석 처리 |
| treatise_echinodermata_2011_vol_t | 참고문헌 조각("Murray Expedition…")을 주석 처리 |
| treatise_chelicerata_1955 | `See Trimeropus.` 상호 참조가 Mastigusa 줄에 섞여 있어 분리 |
| treatise_brachiopoda_1965_vol1 | `Superfamily and Family UNCERTAIN` → `Superfamily UNCERTAIN` |
| treatise_hexapoda_1992 | 첫 줄 ` ---`의 앞 공백을 지움. 공백 때문에 YAML 헤더가 인식되지 않고 분류군으로 들어가고 있었다 |

## 빌드 수정
새 모듈 `scripts/taxon_names.py`를 만들고 Treatise 빌드 스크립트 8개가 쓰도록 했다(brachiopoda, graptolithina, mollusca, porifera, bryozoa, echinodermata, hexapoda, ostracoda).
- `is_subgenus_line()`: `P. (Equirostra) …` 같은 약어 아속 줄을 건너뛴다.
  - 기존 정규식 `^\s+\w+\.\s+\(`은 이미 strip된 줄에 앞 공백을 요구해서 한 번도 맞지 않았다.
  - 그 결과 `P.`, `S.` 같은 약어가 속으로 만들어졌다.
  - 이제 아속 줄 아래의 `=` 줄도 함께 건너뛴다. 그 동의어는 속이 아니라 아속의 것이다.
- `is_noise_line()`: YAML 헤더 잔여물(`scope:`, `---`, `- taxon:`)과 소문자로 시작하는 OCR 산문 줄을 건너뛴다.
- `clean_taxon_name()`
  - 이름 앞뒤의 `?`를 떼고 해당 배치를 questionable로 표시한다.
  - 뒤에 붙은 구두점을 지운다(`Cryptostomata.]` → `Cryptostomata`).
  - 랭크 키워드 뒤의 `Un`, `Unce`, `U`, `and`(복합 헤더)는 `Uncertain`으로 바꾼다.
  - 그 밖에 라틴 단어 하나가 아닌 토큰은 버린다.
- 동의어 줄 `? = X` / `?= X`를 questionable 동의어로 해석한다. 이전에는 `=`라는 이름의 taxon이 만들어졌다.

trilobita(`build_trilobita_db.py`)도 고쳤다.
- `Family ASAPHIDAE?`(JA2002): 과 이름에서 `?`를 떼고, 그 아래 속의 배치를 questionable로 표시한다. 예: Rhinaspis PLACED_IN Asaphidae (questionable).
- `Subfamily ?Paramalungiinae`(1997): `?`를 떼고 배치를 questionable로 표시한다.
- `Family INDET.`는 `INDET`과 같은 것으로 처리한다.

## 결과
| 패키지 | taxa(이전 → 이후) | 규칙 위반 | 접은 이름 중복 |
|---|---|---|---|
| trilobita 0.3.6 → 0.3.7 | 5627 → 5614 | 12 → 0 | 13 → 0 |
| brachiopoda 0.2.8 → 0.2.9 | 5831 → 5803 | 9 + 약어 19 + `and` 3 → 0 | 0 |
| graptolithina 0.1.4 → 0.1.5 | 614 → 610 | 1 + 약어 3 → 0 | 1 → 0 |
| mollusca 0.1.1 → 0.1.2 | 6024 → 6008 | 1 + 약어 13 → 0 | 1 → 0 |
| porifera 0.1.1 → 0.1.2 | 2812 → 2807 | 5 → 0 | 0 |
| bryozoa 0.1.0 → 0.1.1 | 1050 → 1043 | 7 → 0 | 1 → 0 |
| echinodermata 0.1.0 → 0.1.1 | 1836 → 1827 | 9 → 0 | 1 → 0 |
| hexapoda 0.1.0 → 0.1.1 | 2824 → 2815 | 8 → 0 | 1 → 0 |
| ostracoda 0.1.3 → 0.1.4 | 926 → 925 | 1 → 0 | 0 |
| chelicerata 0.1.3 → 0.1.4 | 506 → 506 | 1 → 0 | 0 |

### 정상으로 확인한 것
- 같은 철자의 동명이물(예: Acheilus CLARK 1924와 RAYMOND 1924)은 실제로 서로 다른 분류군이다. 그대로 둔다.
- 짧은 실제 속명은 그대로 둔다: Aka, Ova, Car, Ula, Ija, Iru, Ero, Gog, Sao.
- trilobita PLACED_IN 7300, SYNONYM_OF 1081은 변하지 않았다. validate_trilobita_db는 17/17을 통과했고, South Korea 조회는 31속이다.

## 테스트
`TestTaxonNameRules`를 추가했다. 전체 163개가 통과한다.
- 11개 패키지에서 이름 규칙, 약어, 소문자 시작, 알려진 잡음 단어 검사
- 접은 이름 중복 검사
- Rhinaspis의 questionable 배치 검사

## 참고
- taxon id는 버전 사이에 안정적이지 않다. 이번에도 많이 바뀌었다(brachiopoda는 공통 이름 5790개 중 5452개). 이전 버전들도 같았다.
- 서버 overlay의 user_annotations는 0건이라 잃는 것이 없다.
- bryozoa 원본(treatise_bryozoa_revised_1983)은 자동 OCR 품질이 낮다. 예: `Arthrosrylus`, `Osbumosrylus` 같은 오타, 과 이름이 속 자리에 나열된 줄. 이번에는 규칙 위반만 고쳤고, 원본 전체 정리는 따로 해야 한다.
- ostracoda의 `Jla QPIK, 1937`은 OCR 오타로 의심된다. 원문을 확인해야 한다.

## 릴리스 및 배포
- 태그 `v0.3.9`, GitHub Release 작업 성공.
- paleo-server `/data`에서 10개 패키지를 새 버전으로 교체했다.
  - 릴리스 자산 → 서버 sha256 일치를 확인했다.
  - 이전 파일과 overlay는 `~/backups/scoda-server-20261211-v039/data/`에 백업했다. user_annotations는 모두 0건.
- paleobase 0.2.0의 의존성은 버전 범위(`<0.4.0` 등)라 그대로 맞는다. 바인딩은 이름 기준이다.
- 컨테이너 재시작은 scoda-engine 세션이 맡는다.
