# 145 — Treatise 패키지 SYNONYM_OF 방향 수정

## 배경
PaperMeister와 scoda-engine 세션이 라이브 MCP에서 문제를 보고했다(2026-12-11).
- Treatise 패키지의 SYNONYM_OF가 senior → junior 방향으로 들어가 있다. 예: `Lingula SYNONYM_OF Pharetra`.
- junior는 연도 없는 유효 속으로 등록되어 있다.

엔진 문제가 아니라 trilobase 빌드 스크립트의 버그다.

## 원인
- Treatise TSF에서 `= Junior AUTHOR, YEAR (detail)` 줄은 senior 아래에 있다.
- `build_{taxon}_db.py`는 바로 위 속(senior)을 subject로, `=` 줄의 이름을 object로 넣었다.
- 동의어 줄 해석이 `^(\S+)\s*\(([^)]+)\)$` 형태에만 맞았다. 그래서 저자·연도가 붙은 줄에서는 저자·연도와 detail이 사라졌다.
- `synonyms` view(`junior_taxon_id = subject`)와 trilobita는 subject를 junior로 본다.

## 수정
- 새 모듈 `scripts/treatise_synonyms.py`
  - `parse_treatise_synonym()`
    - 이름, 저자, 연도, detail(괄호 내용과 연도 뒤 꼬리), synonym_type(j.s.s./j.o.s.)을 뽑는다.
    - `?`로 시작하면 status를 questionable로 둔다.
    - `X (Y) AUTHOR` 형태면 아속명 Y를 쓴다.
    - 종 이명(binomen)과 동명이물(homonym) 줄은 None을 돌려준다.
  - `insert_synonym()`: junior SYNONYM_OF senior를 넣는다. 같은 이름(nom. correct.)이면 건너뛴다. junior의 저자·연도를 채운다.
  - `derive_junior_validity()`: 어떤 출처에서도 PLACED_IN되지 않은 junior는 is_valid=0으로 표시한다.
- 4개 빌드 스크립트가 이 모듈을 쓰도록 바꾸고 버전을 올렸다.
- 나머지 6개 Treatise 패키지(bryozoa, chelicerata, coelenterata, echinodermata, hexapoda, ostracoda)는 원본에 동의어 줄이 없다. 코드는 그대로 두었다.

## 결과 (이전 → 이후)
| 패키지 | SYNONYM_OF | subject가 배치된 taxon | object가 미배치 taxon | is_valid=0 | synonym_type 있음 |
|---|---|---|---|---|---|
| brachiopoda 0.2.7 → 0.2.8 | 850 → 793 | 850 → 63 | 743 → 0 | 0 → 660 | 2 → 289 |
| graptolithina 0.1.3 → 0.1.4 | 162 → 152 | 162 → 61 | 104 → 0 | 39 → 106 | 1 → 2 |
| mollusca 0.1.0 → 0.1.1 | 759 → 750 | 759 → 55 | 697 → 0 | 0 → 619 | 171 → 703 |
| porifera 0.1.0 → 0.1.1 | 21 → 20 | 21 → 13 | 10 → 0 | 0 → 7 | 0 → 20 |

### 표 읽는 법
- SYNONYM_OF 수가 줄어든 이유
  - 종 이명 55줄을 건너뛰었다.
  - 동명이물 2줄을 건너뛰었다.
  - 자기 자신을 가리키는 줄(nom. correct.)을 건너뛰었다.
  - 예전에 같은 senior로 겹치던 줄이 합쳐졌다.
- "subject가 배치된 taxon"이 남은 경우: junior지만 다른 출처(예: 2000년판)가 유효 속으로 배치한 이름이다. 유효로 남긴다.
  - 예: Euobolus는 1965년판에서 Obolus의 동의어지만, 2000년판에서는 Obolinae에 배치된다.
  - graptolithina 2023년판의 `(partim)` 동의어도 여기에 해당한다.

### 예시
- `Pharetra SYNONYM_OF Lingula` (1965, j.s.s.), Pharetra는 BOLTON, 1798, is_valid=0
- `Cladograptus SYNONYM_OF Didymograptus` (1955, 1970), Cladograptus는 GEINITZ, 1852, is_valid=0

## 테스트
`TestTreatiseSynonymDirection`을 추가했다. 전체 140개가 통과한다.
- 파서 사례
- Lingula, Didymograptus
- 패키지별 senior 배치 여부
- 미배치 junior의 무효 처리

## 참고
- 이 패키지들에는 `genus_synonyms` 쿼리가 없다.
  - `taxon_assertions(junior)`에서 SYNONYM_OF senior를 볼 수 있다.
  - trilobita의 `genus_synonyms`도 junior 쪽만 보여 준다.
- senior 쪽에서 junior 목록을 보는 쿼리는 아직 없다.

## 릴리스 및 배포
- 태그 `v0.3.8`, GitHub Release 작업 성공.
- paleo-server `/data`에서 4개 패키지를 새 버전으로 교체했다. 릴리스 자산과 sha256 일치.
- 이전 파일과 overlay는 `~/backups/scoda-server-20261211/data/`에 백업했다. overlay의 user_annotations는 모두 0건.
- 컨테이너 재시작은 scoda-engine 세션이 맡기로 했다(그 세션 요청).
