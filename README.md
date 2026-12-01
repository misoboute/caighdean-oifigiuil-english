# Gramadach na Gaeilge – An Caighdeán Oifigiúil (2017): English translation

A complete, **unofficial** English translation of *Gramadach na Gaeilge – An Caighdeán Oifigiúil*, the official standard for written Irish, published by the Houses of the Oireachtas Service (2016; second printing with corrections, 2017).

**Download:** [Word (.docx)](translation/Caighdean_Oifigiuil_2017_English.docx) · [PDF](translation/Caighdean_Oifigiuil_2017_English.pdf) · [Irish original (PDF)](original/Gramadach_na_Gaeilge_An_Caighdean_Oifigiuil_2017.pdf)

> This is not an official publication and is not endorsed by the Houses of the Oireachtas. Where it matters, the Irish original is authoritative. The Houses of the Oireachtas Commission has announced a review of the Caighdeán in 2026; this translation follows the 2017 printing.

## What's in it

- **Everything that explains the grammar is translated:** the prefaces, the rules, headings, notes, table headings and captions, the Table of Options, the Index and the list of corrections to the first printing.
- **The Irish examples stay in Irish.** They are the subject matter of the grammar. Bold and italics in the examples follow the original, so the forms being illustrated stand out as they do there.
- **Numbering is unchanged.** Section numbers (1.4.4, 9.3.10, …), table numbers (Table 5P, …) and cross-references are the same as in the original, so the two can be read side by side.
- **Original page numbers are kept.** Small bracketed numbers in the margin, e.g. `[57]`, mark where each page of the Irish original begins. The Index keeps the original page numbers; it has been re-sorted into English alphabetical order, with the Irish headword in brackets after each main entry. The Contents and List of Tables give the page numbers of the translation itself.
- **Terminology** follows the usual English terms for Irish grammar (*lenition* for *séimhiú*, *eclipsis* for *urú*, *the Central System* for *an Córas Lárnach*, …). The Irish terms appear beside their English equivalents in "Abbreviations and Grammatical Terms"; the full set of decisions is in [`source/GLOSSARY.md`](source/GLOSSARY.md).

Contents: front matter, 11 chapters (the article, the noun, definite and indefinite nouns, the adjective, the verb, the adverb, the copula, the pronoun, numbers, initial mutations, the relative clause), all 149 numbered tables, the Table of Options, the Index and the corrections. The PDF is 204 A4 pages.

## Repository layout

```
original/        the Irish source PDF (Houses of the Oireachtas, 2017)
translation/     the finished translation, .docx and .pdf
source/
  pages/         styled text extraction of every page of the original (pNNN.txt)
  tr/            the translation itself, in a small HTML dialect, one file per chapter (or part of one)
  CONVENTIONS.md the markup used in source/tr
  GLOSSARY.md    Irish → English terminology decisions
  PROGRESS.md    working log
  vbcache.json   frozen extraction of the verb-conjugation grids in Chapter 5
  assets/        images (the compass diagram in 6.4)
  index/         intermediate files used to rebuild the Index
scripts/         the build pipeline (see below)
```

## How it was made

1. **Extraction:** `scripts/extract.py` reads the original with pdfplumber and writes one layout-preserving text file per page, with `<b>`/`<i>` marking the fonts (`source/pages/`).
2. **Translation:** the text was translated chapter by chapter into `source/tr/*.html`, a restricted HTML dialect described in [`source/CONVENTIONS.md`](source/CONVENTIONS.md): headings, numbered paragraphs, lettered lists, example boxes, tables with merged cells, and page markers.
3. **Parsing:** `scripts/parse.py` turns the chunks into a JSON AST.
4. **Typesetting:** `scripts/build.js` renders the AST to Word with [docx](https://www.npmjs.com/package/docx): styles, tables, example boxes, running headers, Contents and List of Tables.
5. **Pagination:** `scripts/finish.py` converts the document to PDF with LibreOffice, reads the page numbers of the headings and tables back from the PDF bookmarks, and rebuilds, so the Contents and List of Tables carry the right page numbers.
6. **Index:** `ixcols.py` → `ixparse.py` → `ixbuild.py` → `ixhtml.py` extract the original's three-column index, rebuild its structure, translate it and generate `source/tr/13_index.html`.

Helpers: `verbgrid.py` (verb grids), `fontprobe.py` (font inspection), `ixextract.py` (index column probe), `sheet.py` (contact sheets of rendered pages for visual checks).

## Building

Requirements:

- Python 3.10+ (`pip install -r requirements.txt`)
- Node.js 18+ (`npm install`, which installs docx 9.x)
- LibreOffice (`soffice` on the PATH, or set `SOFFICE=/path/to/soffice`)
- poppler-utils (`pdfinfo`, `pdftotext`)
- The Carlito font (LibreOffice's metric-compatible stand-in for Calibri), to reproduce the same pagination

```bash
npm install
pip install -r requirements.txt
scripts/make.sh             # → build/final.docx and build/final.pdf
scripts/make.sh --publish   # also copies them into translation/
```

To fix a translation, edit the relevant file in `source/tr/`, rebuild, and run `python3 scripts/qa.py` (coverage of every table and section number, leftover Irish in the prose, and a check that every example made it into the PDF). Working on it with Claude Code? See [`CLAUDE.md`](CLAUDE.md).

To regenerate the page extraction or the Index from the original:

```bash
python3 scripts/extract.py original/Gramadach_na_Gaeilge_An_Caighdean_Oifigiuil_2017.pdf source/pages
python3 scripts/ixcols.py original/Gramadach_na_Gaeilge_An_Caighdean_Oifigiuil_2017.pdf source/index/cols.txt 249 253
python3 scripts/ixparse.py source/index/cols.txt source/index/entries.json
python3 scripts/ixbuild.py source/index/entries.json source/index/tree.json
python3 scripts/ixhtml.py source/index/tree.json source/tr/13_index.html
```

## Corrections

Spotted a mistranslation or a typo? Open an issue or a pull request. The translation lives in `source/tr/`.

## Licence and attribution

This repository is under two licences:

- **The translation and its sources** (`translation/`, `source/`, `README.md`): [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) (CC BY 4.0); see [`LICENSE`](LICENSE). Credit: *Gramadach na Gaeilge – An Caighdeán Oifigiúil (2017): English translation*, by Muhammad Ismail Soboute and Claude (Anthropic).
- **The scripts** (`scripts/`, `package.json`, `requirements.txt`): MIT; see [`scripts/LICENSE`](scripts/LICENSE).

The original, *Gramadach na Gaeilge – An Caighdeán Oifigiúil* (© Houses of the Oireachtas, 2016–2017), included in `original/`, is re-used and translated under the [Oireachtas (Open Data) PSI Licence](https://www.oireachtas.ie/en/copyright-and-reuse), which applies the same CC BY 4.0 licence. Changes made: the explanatory text has been translated into English (Irish examples retained), the book has been re-typeset, and the Index has been re-sorted into English order. This translation is unofficial and is not endorsed by the Houses of the Oireachtas.

## Credits

A collaboration between Ismail ([misoboute](https://github.com/misoboute)) and Claude (Anthropic), December 2026.

Bain sult as!
