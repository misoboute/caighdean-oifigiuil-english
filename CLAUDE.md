# CLAUDE.md

Unofficial English translation of *Gramadach na Gaeilge – An Caighdeán Oifigiúil* (Houses of the Oireachtas, 2017 printing), typeset to Word and PDF from hand-written HTML sources. Read `README.md` for the overview; this file is the working guide.

## Layout

- `original/` – the Irish source PDF. Never modify.
- `source/pages/pNNN.txt` – styled text of each PDF page of the original (`<b>`, `<i>` mark fonts). NNN is the **PDF page**; printed page = PDF page − 28 from p029 on (front matter is roman).
- `source/tr/*.html` – **the translation**. Concatenated in filename order: `00_front`, `01_ch01`, `02a_ch02` … `11b_ch11`, `12_options`, `13_index`, `14_errata`.
- `source/CONVENTIONS.md` – the markup dialect (authoritative; read it before editing `tr/`).
- `source/GLOSSARY.md` – terminology decisions (authoritative; keep the translation consistent with it).
- `source/vbcache.json` – frozen verb-grid rows for Chapter 5 (`<vb p=… b=…/>` placeholders). Do not regenerate.
- `source/index/` – intermediates for the Index; `13_index.html` is **generated** by `scripts/ixhtml.py` (edit the dictionaries there, not the HTML).
- `translation/` – the published .docx/.pdf. Only ever written by `scripts/make.sh --publish`; never edit by hand.
- `build/` – scratch output (git-ignored).

## Build and check

```bash
npm install && pip install -r requirements.txt   # once
scripts/make.sh              # two-pass build → build/final.docx, build/final.pdf (prints the page count)
python3 scripts/qa.py        # tables/sections coverage, leftover Irish, examples present in the PDF
scripts/make.sh --publish    # when happy: copy into translation/ and commit
```

Needs Node 18+, Python 3.10+, LibreOffice (`soffice`, or set `SOFFICE=/path/to/soffice`), poppler-utils, and the Carlito font (metric clone of Calibri; on Debian/Ubuntu `fonts-crosextra-carlito`). A full build takes a few minutes; most of it is LibreOffice converting to PDF twice.

Expected state of a clean build: **204 pages**; `qa.py` reports 149/149 tables, no missing sections (3.1.9–3.1.11 show as harmless "extra"), 0 Irish hits, and ~20 "not found" lines that are only line-break/hyphenation/page-marker noise. A big change in page count after a layout tweak means something is wrong (see "Pitfalls").

Visual check of pages (do it after any layout change):

```bash
pdftoppm -r 60 -f 150 -l 155 -png build/final.pdf /tmp/pg && python3 scripts/sheet.py /tmp/sheet.jpg 3 /tmp/pg-*.png
```

## Translation rules

- Translate everything explanatory: rules, headings, notes, captions, table headings, front and back matter.
- **Irish examples stay in Irish, unglossed**, with the original bold/italics. Irish words cited in English prose are italic.
- Keep section numbers, table IDs (Table 5P …) and cross-references exactly as in the original.
- Keep a `<pb n="…"/>` marker where each original page starts (the Index and readers rely on them).
- Use the GLOSSARY terms: lenition (séimhiú), eclipsis (urú), the Central System / the Lenition System, strong/weak plural, verbal noun, autonomous verb (aut.), analytic/synthetic form, dependent/independent form, abstract/cardinal/personal/ordinal number, the Long-established/Simplified System, antecedent, resumptive pronoun, parenthetical clause, comparative clause, …
- Recurring phrases: *Tabhair faoi deara* → "Note that …" (`<p class="note">`); *Nóta:* → `<b>Note:</b>`; *(sa bhrí X)* → "(in the sense of ‘X in English’)"; Irish abbreviations become English ones (masc., fem., pl., gen., aut., contd.).
- British/Irish spelling, "e.g.," with comma, typographic quotes and apostrophes (d’, m’, b’), en dash –.
- A sentence starting with an Irish word keeps it italic and capitalised: "<i>Thú</i> is used …".
- Faithfulness over polish: obvious typos in the original are kept as printed (e.g. the repeated "ochtú" in Table 10C) unless the corrections list (`14_errata.html`) fixes them.

## Pipeline

`parse.py` (HTML → `build/ast.json`) → `build.js` (AST → .docx with the `docx` npm package) → `finish.py fields` (page-number fields) → `finish.py pdf` (LibreOffice export with bookmarks as named destinations) → `finish.py pages` (read destinations → `build/pages.json`) → second `build.js` + `fields` + `pdf` pass so the Contents and List of Tables carry real page numbers.

## Pitfalls (learned the hard way)

- **LibreOffice chains "keep with next" through tables.** Example boxes (`div.ex`) are one-row shaded tables; their lines must not carry keepNext, or whole sections chain together and pages go half empty (one layout change once added 47 blank-ish pages). Boxes of ≤14 lines use `cantSplit` instead. The lead-in rule in `build.js` (short paragraphs ending in ":" or "–", bold-only sub-headings) only applies keepNext when the next paragraph does not continue a chain. Any new keep rule: rebuild, compare the page count, look at thumbnails.
- Bookmark names must be alphanumeric only (LibreOffice exports "_" as "5F" in destination names); `bmName()` in `build.js` strips everything else.
- LibreOffice computes PAGEREF itself and only in arabic numerals, so roman front-matter page numbers are written as static text.
- Table header rows repeat across pages only when the table has at most one band row; tables of up to 42 lines are kept together.
- Rows of verb/summary tables that must stay aligned use `<tr class="split" data-fixed="k">` (see CONVENTIONS).
- `vbcache.json` block indices depend on the extractor; regenerating it silently shifts rows.
- Images (`<img src="assets/…">`) resolve relative to `source/` (`CAIGHDEAN_SRC` is set by `make.sh`).

## Conventions for changes

- Edit `source/tr/` (or the scripts), rebuild, run `qa.py`, look at the pages you touched, then `make.sh --publish` and commit sources and `translation/` together.
- Log notable decisions in `source/PROGRESS.md`; add new terminology to `source/GLOSSARY.md` first, then use it everywhere.
- Licences: the translation and `source/` are CC BY 4.0 (`LICENSE`); `scripts/` is MIT (`scripts/LICENSE`); the original is © Houses of the Oireachtas under the Oireachtas (Open Data) PSI Licence. Keep the attribution in `README.md` intact.
