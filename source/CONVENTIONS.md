# Caighdeán translation — working conventions (read after any context reset)

Task: full English translation of "Gramadach na Gaeilge: An Caighdeán Oifigiúil" (2017, second printing),
256 PDF pages, delivered as .docx (docx-js builder) + .pdf (LibreOffice export of the docx).
User chose: Irish examples stay in Irish, NOT glossed. Translate all explanations, headings, table
headers/labels, captions, notes, front/back matter.

Source pages: source/pages/pNNN.txt (NNN = PDF page). <b> = bold/semibold, <i> = italic.
PDF page -> original printed page: p >= 29 => p-28; front matter roman (p5 = v).
Output chunks: source/tr/NN_name.html (HTML fragments, concatenated in filename order).
Progress log: source/PROGRESS.md. Terminology: source/GLOSSARY.md (keep consistent!).

## Markup (only these)
- `<pb n="57"/>` original page marker at the start of each original page's content (inline if mid-paragraph).
- `<h1 data-ch="1">The Article</h1>` chapter; `<h1 class="fm">Preface</h1>` unnumbered front/back matter.
- `<h2 data-num="1.2">Title</h2>` section; `<h3 data-num="3.3.1">Title</h3>` subsection that is a real heading
  (the ones listed in the original contents); `<h4>Title</h4>` unnumbered minor heading (e.g. "The Cases").
- `<p>` body; `<p class="np" data-num="1.4.3">` numbered paragraph (number hangs);
  `<p class="li" data-label="(m)">` labelled item, add `data-level="2"` for nested (i), (ii) under (a);
- `<p class="note">` the original's "Tabhair faoi deara ..." (Note that ...) / boxed remarks;
  `<p class="nb">` N.B. paragraphs (write "N.B." at the start of the text).
- `<div class="ex"><p>..</p>..</div>` shaded example box, one `<p>` per example line, keep <b> highlights.
- Tables: `<table data-id="1A" data-widths="12,22,14,22,30">` (percent widths, sum 100)
  `<caption>Title without the 'Table 1A' prefix</caption>`; rows `<tr class="band"><td colspan=N>MASCULINE</td></tr>`
  (dark band), `<tr class="hd"><th>..</th></tr>` (header row), normal `<tr><td rowspan="2">..</td>..</tr>`.
  `<br/>` for line breaks in cells. Footnote under table: `<p class="tnote">*...</p>`.
  Unnumbered/plain two-column lists: `<table class="plain" data-widths="30,70">` (no borders, no caption).
  Continued tables: separate table with same data-id + `data-cont="1"` only if the original splits with a
  new caption "(ar lean.)"; otherwise merge a page-split table into ONE table.
- Inline: `<b>`, `<i>`, `<sup>`, `<br/>`. Escape & as &amp;. Use typographic quotes “ ” ‘ ’ and en dash –.

## Style
- British/Irish English spelling (-ise, colour), "e.g.," as in original. Keep section numbering and
  cross-references exactly ("see 2.1.2", "see Table 5P").
- Irish examples: keep exactly, incl. italics/bold. Irish words cited in running text stay italic.
- Headings: Title Case. Chapter titles as in GLOSSARY.
- Abbreviations (English): contd., fem., masc., gen., gen. pl., pl., aut., dat., sg. (see front matter).
- Do not add glosses. Translator's notes only where unavoidable, as `[Translator's note: ...]` sparingly.
- Extra attrs: `<p data-indent="2">` plain paragraph aligned with level-2 item text; li `data-level="3"` allowed;
  `<h3 data-toc="1">` only for subsections listed in the original contents (3.3.x, 10.2.7, 10.2.8);
  `<h1 class="bm" data-cols="2">` back-matter section (Index uses 2 cols); `<h1 class="fm" data-toc="0">` = not in contents.
  Cell classes: `<td class="lab">` beige label cell; table class `nolab` = no beige first column.
  `<div class="ex" data-level="2">` forces box indent. Index entries: `<p class="ixl">A</p>`, `<p class="ix1">`, `<p class="ix2">`.
- Build: scripts/make.sh (parse -> docx-js -> PAGEREF fields -> LibreOffice PDF, two passes). Output build/final.docx/.pdf
- Table class `exg`: shaded two/three-column example grid (e.g. "X → Y" examples), no borders.
- Example-box line indent: `<div class="ex"><p data-indent="1">` (e.g. "but ..." contrast lines). Empty `<p></p>` = blank line.
- Verb tables: <vb p=PDFPAGE b=BLOCK/> placeholders expand from source/vbcache.json (frozen; do not regenerate without re-checking indices)
- Row class `sub`: beige sub-heading row (e.g. "The Indicative Mood") inside a table.
- Images: `<img src="assets/x.png" data-width="15"/>` (width in cm), block level, centred.
- Split rows (verb and summary tables): `<tr class="split" data-fixed="k">`: cells after the first k hold stacked
  lines separated by `<br/>`. k=0 expands the row into one table row per line (grouped, no inner borders), so the
  columns stay aligned whatever wraps; k>=1 (default) keeps the first k cells spanning the group and pads the
  stacked cells where a wrap is predicted.
