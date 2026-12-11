# TSF 원본 작성 가이드 (Treatise → `data/sources/*.txt`)

Treatise PDF에서 TSF(Taxonomic Source Format) 원본을 새로 만들 때 따르는 실무 지침이다.

| 문서 | 내용 |
|---|---|
| `docs/Taxonomic Source Format Specification v0.1.md` | TSF 형식 사양 |
| `.claude/skills/pdf-to-taxonomy/SKILL.md` | PDF 추출 도구 사용법(`scripts/pdf_to_tsf/`) |
| 이 문서 | 빌드 스크립트가 실제로 요구하는 것, 지금까지 발견된 잘못, 완료 기준 |

## 1. 기본 원칙

1. **한 줄에 분류군 하나.**
   - 설명, 진단, 토론, 도판 설명, 참고문헌, "[See X, 1969, p. 82.]" 같은 상호 참조는 넣지 않는다.
   - 예: archaeocyatha 1972의 `See OKUNEVA, 1969`, `In ZHURAVLEVA, …`는 속이 아니라 상호 참조나 인용 조각이었다.
2. **랭크는 줄 맨 앞의 키워드로 정해진다.**
   - 쓰는 키워드: `Class`, `Subclass`, `Order`, `Suborder`, `Superfamily`, `Family`, `Subfamily`
   - 키워드가 없는 줄은 모두 **속(Genus)** 으로 들어간다.
   - 그래서 `Chondrillidae …`처럼 과 이름을 키워드 없이 쓰면 "Chondrillidae"라는 속이 생긴다. 반드시 `Family CHONDRILLIDAE …`로 쓴다.
3. **부모는 들여쓰기가 아니라 직전의 더 높은 랭크 줄이다.**
   - 속은 바로 위에 나온 Family 또는 Subfamily 줄에 붙는다.
   - 그러므로 **책의 순서 그대로** 쓰고, 과 머리줄을 빠뜨리지 않는다. 과 머리줄이 빠지면 그 과의 속 전부가 앞 과에 잘못 붙는다.
   - 들여쓰기(2칸씩)는 사람이 읽기 위한 것이지만 지킨다. 탭 금지.
4. **책에 있는 것만 쓴다.** 빠진 정보를 추측해 채우지 않는다. 확실하지 않으면 `# 확인 필요: …` 주석으로 남긴다.

## 2. 줄 형식

```
---
reference: Selden, P.A. (ed.), 2015. Treatise on Invertebrate Paleontology, Part E (Revised), Porifera, Volume 4 ... (서지 전체)
scope:
  - taxon: Hypercalcified Porifera
    coverage: comprehensive
notes: |
  PDF pages N–M (printed E123–E456) extracted. 추출 방법, 생략한 부분.
---

Class DEMOSPONGEA Sollas, 1885
  Order AGELASIDA Hartman, 1980
    Family ASTROSCLERIDAE Lister, 1900
      Astrosclera LISTER, 1900 [*A. willeyana] | Indo-Pacific | REC
      ?Ceratoporella HICKSON, 1911 [*C. nicholsoni; OD] | Caribbean | REC
        = Synonymella AUTHOR, 1950 (j.s.s.)
    Family UNCERTAIN
      Othergenus AUTHOR, 1990 [*O. primus] | Spain | LJUR
```

- **파일 머리**
  - 첫 줄은 정확히 `---`다. 앞에 공백이 있으면 안 된다. hexapoda는 앞 공백 하나 때문에 머리 전체가 분류군으로 들어갔다.
  - `reference:`는 반드시 쓴다.
- **상위 랭크 줄**: `Rank NAME Author, Year`. 이름은 대문자로 써도 되고, 빌드가 첫 글자만 대문자로 바꾼다.
- **속 줄**: `Genus AUTHOR, YEAR [*모식종] | 분포/산출 | 지질시대 코드`
  - 지질시대 코드는 **마지막 `|` 칸**에 쓴다. 코드는 `SKILL.md`의 Temporal codes를 따른다(`LCAM`, `MORD`, `UJUR`, `REC` 등). 책에 연대가 있으면 반드시 넣는다.
  - 분포 칸은 책의 표기를 그대로 둔다. 없으면 빈칸(`| |`)으로 둔다.
  - 불확실한 소속은 앞에 `?`를 붙인다(`?Spirillicyathus`). 책에 `?`가 인쇄되어 있으면 빠뜨리지 않는다.
- **동의어 줄**: 상위 이명(유효 속) **아래**, 한 단계 더 들여 `= 하위이명 AUTHOR, YEAR (j.s.s.)`로 쓴다.
  - 불확실하면 `? = X`로 쓴다.
  - 철자 변형은 `~ X`로 쓴다.
  - 동명이물(homonym) 메모는 동의어 줄로 쓰지 않는다.
- **아속**: `P. (Equirostra) AUTHOR, YEAR …`처럼 쓰면 빌드가 건너뛴다(패키지는 속 단위). 아속의 동의어도 함께 건너뛴다.
- **불확실 묶음**: 책의 "Family Uncertain", "Order and Family Uncertain"은 `Family UNCERTAIN`, `Order UNCERTAIN`처럼 랭크 하나로 쓴다.
- **분류군이 아닌 메모**는 `#`로 시작하는 주석 줄로 쓴다.

## 3. 이름 규칙 (scoda-engine 이름 검색 규칙)

- 이름 칸에는 **라틴 문자 이름만** 쓴다.
  - 저자, 괄호, 약어(`P.`), 구두점(`Cryptostomata.]`)을 넣지 않는다.
  - 키릴 문자가 섞이지 않게 한다. OCR이 `о`, `а`, `е`, `Р`를 키릴로 읽은 사례가 brachiopoda에 12건 있었다.
- 억양 부호와 분음 부호는 쓰지 않는다(ICZN 제27조): `Kloučekia` → `Kloucekia`. 원래 표기는 주석에 남긴다.
- OCR이 자주 혼동하는 글자: t→r(`-dicrya`), t→c/e, l→i, rn→m(`Osbumo-`), f→j, ö→Q/0(`QPIK`=ÖPIK), 하이픈 줄바꿈(`KON- YUSHKOV`).
  - **속명은 책의 색인과 대조한다.** 색인은 OCR 품질이 좋은 편이다. 색인에 없는 이름은 OCR 오류일 가능성이 높다.

## 4. 추출 절차

1. 대상 PDF에서 체계 분류 부분의 쪽 범위를 정하고, 인쇄 쪽(E53)과 PDF 쪽의 차이를 기록한다(`notes:`에 남김).
2. `scripts/pdf_to_tsf/extract_pages.py <pdf> <시작> <끝> --raw`로 표본 몇 쪽을 보고 두 단 분리가 제대로 되는지 확인한다. 그다음 전체를 추출한다.
3. **텍스트 층이 나쁜 쪽은 쪽 이미지를 직접 읽는다.** 글자 깨짐, 단 섞임, 표 형태의 연대 그림이 있는 쪽이 해당한다.
4. 과 머리줄과 상위 랭크 줄이 모두 들어갔는지 책의 목차(classification outline)와 대조한다.
5. 속명을 책의 색인과 대조한다. 그래도 남는 불일치는 쪽 이미지로 확인한다.
6. `python scripts/check_tsf.py data/sources/<파일>.txt`를 돌려 오류(ERROR)를 0으로 만든다. 경고(WARN)는 하나씩 확인한다.

## 5. 완료 기준

- `check_tsf.py` ERROR 0.
- 과 수와 속 수가 책과 대략 맞는다. 예: 속 1,238개에 과 52개라면 과 머리줄이 빠진 것이다.
- 지질시대 코드가 없는 속이 거의 없다. 책에 연대가 없는 항목만 비운다.
- 파일 머리의 `notes:`에 다음을 적는다.
  - 추출한 PDF 쪽과 인쇄 쪽 범위
  - 쪽 이미지로 확인한 부분
  - 생략한 부분과 그 이유
- 기존 파일을 다시 만드는 경우에는 이전 파일과 속 목록을 비교한다. 사라지거나 새로 생긴 이름을 목록으로 보고한다.

## 6. 지금까지 발견된 잘못 (재발 방지용)

| 파일 | 잘못 |
|---|---|
| treatise_porifera_revised_2004_vol3 | 속 1,238개에 과 52개. 상위 랭크가 거의 없고, 들여쓰기가 1칸뿐이며, 지질시대 코드가 없다(1,237줄) |
| treatise_porifera_revised_2015_vol5 | 속 301개에 과 3개. 과 이름이 속 자리에 있다 |
| treatise_porifera_revised_2015_vol4 | 과 이름이 속 자리에 있다(Chondrillidae, Astroscleridae, Minchinellidae, Disjectoporidae). 종 저자 `Le Maitre, 1935`가 속으로 들어갔다. 머리줄 OCR이 `Class And Orde`로 깨졌다 |
| treatise_archaeocyatha_revised_1972 | 과·상과 이름 197개가 속 자리에 있다. `[See …]` 상호 참조와 인용 조각이 속으로 들어갔다. `[*C. loeulatus]`처럼 모식종 OCR 오류가 있다 |
| treatise_hexapoda_1992 | 첫 줄 앞 공백 때문에 머리를 인식하지 못했다 |
| treatise_bryozoa_revised_1983 | t→r 같은 OCR 오타(Arthrosrylus 등), 설명문 줄, 잘린 `Family Un` |
