// Build the translated Caighdeán .docx from the parsed AST.
// Usage: node build.js ast.json pages.json out.docx
const fs = require('fs');
const d = require('docx');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  AlignmentType, HeadingLevel, TabStopType, Bookmark, InternalHyperlink, Header, Footer, PageNumber,
  NumberFormat, SectionType, VerticalAlign, TableLayoutType, Tab, ImageRun,
} = d;

const ast = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const pagesMap = fs.existsSync(process.argv[3]) ? JSON.parse(fs.readFileSync(process.argv[3], 'utf8')) : {};
const OUT = process.argv[4];

// ---------- geometry & palette
const PAGE_W = 11906, PAGE_H = 16838;
const MARG = { top: 1191, bottom: 1134, left: 1134, right: 1134, header: 567, footer: 567, gutter: 0 };
const TEXT_W = PAGE_W - MARG.left - MARG.right; // 9638
const X = 794;      // body text indent (1.4 cm)
const STEP = 482;   // item indent step (0.85 cm)
const FONT = 'Calibri';
const NAVY = '1F2A5C', SLATE = '56698A', BEIGE = 'E9DFD3', LIGHT = 'F8F4EF', EXBOX = 'F2ECE4', GREY = '7F7F7F', RULE = '9AA5BD';
const SZ = 22;      // body 11 pt
const SZ_TBL = 19;  // tables 9.5 pt
const SZ_EX = 21;   // examples 10.5 pt

// ---------- helpers
const slug = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '').slice(0, 30);
const plainText = (runs) => (runs || []).map(r => r.t || '').join('');

function runs2(runs, base = {}) {
  const out = [];
  for (const r of runs || []) {
    if (r.br) { out.push(new TextRun({ break: 1, font: FONT, size: base.size })); continue; }
    if (r.pb !== undefined) {
      out.push(new TextRun({ text: `[${r.pb}]`, font: FONT, size: 15, color: GREY }));
      out.push(new TextRun({ text: ' ', font: FONT, size: base.size }));
      continue;
    }
    if (r.pgdemo) { out.push(new TextRun({ text: r.t, font: FONT, size: 15, color: GREY })); continue; }
    out.push(new TextRun({
      text: r.t, font: FONT, size: base.size, color: base.color,
      bold: !!(r.b || base.bold), italics: !!(r.i || base.italics), superScript: !!r.sup,
      underline: r.u ? {} : undefined, smallCaps: base.smallCaps,
    }));
  }
  return out;
}
const hasBr = (runs) => (runs || []).some(r => r.br);

// ---------- bookmarks / toc collection
let bmCount = {};
function bmName(base) {
  let n = base.replace(/[^A-Za-z0-9]/g, '');
  if (!/^[A-Za-z]/.test(n)) n = 'b' + n;
  n = n.slice(0, 36);
  if (bmCount[n]) { bmCount[n] += 1; n = n + 'z' + bmCount[n]; } else bmCount[n] = 1;
  return n;
}
const tocEntries = [];   // {level, num, title, bm}
const tableEntries = []; // {chapter, id, title runs, bm}
let currentChapter = null;

// keep short lead-in paragraphs with the table/example box that follows them
for (let k = 0; k < ast.length - 1; k++) {
  const b = ast[k], nx = ast[k + 1];
  if (b.type === 'p' && (nx.type === 'table' || nx.type === 'ex') && plainText(b.runs).length < 400) b.keepWithNext = true;
}
// assign bookmarks first pass
for (const b of ast) {
  if (b.type === 'h1') {
    const title = plainText(b.runs);
    if (b.ch) { b.bm = bmName('ch' + b.ch); currentChapter = { ch: b.ch, title }; }
    else { b.bm = bmName('fm' + slug(title)); currentChapter = { ch: null, title }; }
    if (b.toc !== '0') tocEntries.push({ level: 1, num: b.ch ? `Chapter ${b.ch}` : null, title, bm: b.bm, ch: b.ch });
  } else if (b.type === 'h2' || b.type === 'h3') {
    b.bm = bmName('s' + (b.num || slug(plainText(b.runs))).replace(/\./g, 'x'));
    if (b.type === 'h2' || b.toc === '1') tocEntries.push({ level: b.type === 'h2' ? 2 : 3, num: b.num, title: plainText(b.runs), bm: b.bm });
  } else if (b.type === 'table' && b.id && !b.cont) {
    b.bm = bmName('tbl' + b.id);
    tableEntries.push({ chapter: currentChapter, id: b.id, caption: b.caption, bm: b.bm });
  }
}

const pgRun = (bm, opts = {}) => {
  const v = pagesMap[bm];
  const txt = (v && /^[ivxlc]+$/.test(v)) ? v : `§PG:${bm}§`;
  return new TextRun({ text: txt, font: FONT, size: opts.size || SZ, bold: opts.bold });
};

// ---------- block builders
function pageMarker(n) {
  return new Paragraph({
    alignment: AlignmentType.RIGHT, keepNext: true, spacing: { before: 0, after: 0, line: 220, lineRule: 'auto' },
    children: [new TextRun({ text: `[${n}]`, font: FONT, size: 15, color: GREY })],
  });
}

function heading(b, firstInSection) {
  const kids = [];
  let style, pPr = {};
  if (b.type === 'h1') {
    style = 'Heading1';
    if (b.ch) {
      kids.push(new TextRun({ text: `Chapter ${b.ch}`, font: FONT, size: 36, color: NAVY }));
      kids.push(new TextRun({ text: '  |  ', font: FONT, size: 36, color: RULE }));
      kids.push(...runs2(b.runs, { size: 36, bold: true, color: NAVY }));
    } else kids.push(...runs2(b.runs, { size: 36, bold: true, color: NAVY }));
    pPr.pageBreakBefore = !firstInSection;
  } else if (b.type === 'h2') {
    style = 'Heading2';
    if (b.num) kids.push(new TextRun({ text: b.num, font: FONT, bold: true, color: NAVY, size: 26 }), new TextRun({ children: [new Tab()], size: 26 }));
    kids.push(...runs2(b.runs, { size: 26, bold: true, color: NAVY, smallCaps: true }));
  } else if (b.type === 'h3') {
    style = b.toc === '1' ? 'Heading3' : 'SubHeading';
    if (b.num) kids.push(new TextRun({ text: b.num, font: FONT, bold: true, color: NAVY, size: 23 }), new TextRun({ children: [new Tab()], size: 23 }));
    kids.push(...runs2(b.runs, { size: 23, bold: true, color: NAVY }));
  } else { // h4
    style = 'MinorHeading';
    kids.push(...runs2(b.runs, { size: 23, bold: true, color: NAVY, smallCaps: true }));
  }
  const children = b.bm ? [new Bookmark({ id: b.bm, children: kids })] : kids;
  return new Paragraph({ style, children, ...pPr });
}

function para(b, ctx) {
  const cls = (b.cls || '').split(/\s+/);
  let left = X, hanging = 0, children = [], tabStops = [], spacing = { after: 120 }, border, align = AlignmentType.JUSTIFIED, size = SZ;
  let keepNext = false, keepLines = false;
  const lvl = parseInt(b.level || '1', 10);
  if (cls.includes('np')) {
    left = X; hanging = X; tabStops = [{ type: TabStopType.LEFT, position: X }];
    children.push(new TextRun({ text: b.num || '', font: FONT, bold: true, color: NAVY, size }), new TextRun({ children: [new Tab()], size }));
    children.push(...runs2(b.runs, { size }));
    ctx.indent = X;
  } else if (cls.includes('li')) {
    left = X + lvl * STEP; hanging = STEP; tabStops = [{ type: TabStopType.LEFT, position: left }];
    children.push(new TextRun({ text: b.label || '', font: FONT, size }), new TextRun({ children: [new Tab()], size }));
    children.push(...runs2(b.runs, { size }));
    ctx.indent = left;
  } else if (cls.includes('note') || cls.includes('nb')) {
    left = b.level ? X + (lvl - 1) * STEP : Math.max(X, ctx.indent);
    left += 170;
    border = { left: { style: BorderStyle.SINGLE, size: 18, color: RULE, space: 8 } };
    let rr = b.runs;
    if (cls.includes('nb') && rr.length && rr[0].t && rr[0].t.startsWith('N.B.')) {
      children.push(new TextRun({ text: 'N.B.', font: FONT, bold: true, color: NAVY, size }));
      rr = [{ ...rr[0], t: rr[0].t.slice(4) }, ...rr.slice(1)];
    }
    children.push(...runs2(rr, { size }));
    spacing = { before: 60, after: 160 };
  } else if (cls.includes('tnote')) {
    left = 0; size = 18; spacing = { before: 0, after: 200 }; align = AlignmentType.LEFT;
    children.push(...runs2(b.runs, { size }));
  } else if (cls.includes('sig')) {
    left = X; spacing = { before: 280, after: 120 }; align = AlignmentType.LEFT;
    children.push(...runs2(b.runs, { size }));
  } else if (cls.includes('ix1') || cls.includes('ix2') || cls.includes('ix3') || cls.includes('ixl')) {
    // index entries: handled with small type, hanging indent
    size = 18; align = AlignmentType.LEFT;
    if (cls.includes('ixl')) { // letter heading
      left = 0; spacing = { before: 200, after: 80 }; keepNext = true;
      children.push(...runs2(b.runs, { size: 24, bold: true, color: NAVY }));
    } else {
      const depth = cls.includes('ix1') ? 0 : cls.includes('ix2') ? 1 : 2;
      left = 340 + depth * 284; hanging = 340; spacing = { before: depth === 0 ? 60 : 0, after: 0, line: 240 };
      children.push(...runs2(b.runs, { size, bold: false }));
      keepLines = true;
    }
  } else {
    const ind = parseInt(b.indent || '0', 10);
    left = X + ind * STEP;
    children.push(...runs2(b.runs, { size }));
    ctx.indent = left;
  }
  if (b.align === 'center') align = AlignmentType.CENTER;
  if (b.align === 'right') align = AlignmentType.RIGHT;
  if (hasBr(b.runs) && align === AlignmentType.JUSTIFIED) align = AlignmentType.LEFT;
  if (ctx.afterTable) { spacing = { ...spacing, before: Math.max(spacing.before || 0, 160) }; }
  if (b.keepWithNext) keepNext = true;
  return new Paragraph({
    children, alignment: align, tabStops, border, keepNext, keepLines,
    indent: { left, hanging: hanging || undefined },
    spacing: { line: spacing.line || 264, lineRule: 'auto', before: spacing.before || 0, after: spacing.after },
  });
}

const NOB = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
const WHITEB = { style: BorderStyle.SINGLE, size: 12, color: 'FFFFFF' };

function exBox(b, ctx) {
  const left = (b.level ? X + (parseInt(b.level, 10) - 1) * STEP : ctx.indent) + 227;
  const w = Math.max(3000, TEXT_W - left - 1134);
  const paras = b.lines.map((l, k) => new Paragraph({
    alignment: AlignmentType.LEFT, spacing: { before: 0, after: 0, line: 264, lineRule: 'auto' }, keepNext: false,
    indent: l.indent ? { left: 397 * parseInt(l.indent, 10) } : undefined,
    children: runs2(l.runs, { size: SZ_EX }),
  }));
  return new Table({
    width: { size: w, type: WidthType.DXA }, columnWidths: [w], indent: { size: left, type: WidthType.DXA },
    layout: TableLayoutType.FIXED,
    borders: { top: NOB, bottom: NOB, left: NOB, right: NOB, insideHorizontal: NOB, insideVertical: NOB },
    rows: [new TableRow({ cantSplit: b.lines.length <= 14, children: [new TableCell({
      width: { size: w, type: WidthType.DXA }, shading: { fill: EXBOX, type: ShadingType.CLEAR, color: 'auto' },
      margins: { top: 90, bottom: 90, left: 170, right: 170 }, borders: { top: NOB, bottom: NOB, left: NOB, right: NOB },
      children: paras,
    })] })],
  });
}

function dataTable(tb, ctx) {
  const exg = (tb.cls || '').includes('exg');
  const plain = (tb.cls || '').includes('plain') || exg;
  const indent = exg ? X + STEP : (plain ? X : 0);
  const width = TEXT_W - indent;
  // number of columns
  let ncols = tb.widths.length;
  if (!ncols) ncols = Math.max(...tb.rows.map(r => r.cells.reduce((s, c) => s + c.colspan, 0)));
  let ws = tb.widths.length === ncols ? tb.widths : Array(ncols).fill(100 / ncols);
  const tot = ws.reduce((a, b2) => a + b2, 0);
  let colW = ws.map(w => Math.floor(width * w / tot));
  colW[colW.length - 1] += width - colW.reduce((a, b2) => a + b2, 0);
  const size = tb.fs ? parseInt(tb.fs, 10) : (exg ? SZ_EX - 1 : plain ? 20 : SZ_TBL);
  const occupied = []; // occupied[r][c]
  const rows = [];
  const nBands = tb.rows.filter(r => (r.cls || '').includes('band')).length;
  let headerRun = nBands <= 1;
  const lines = tb.rows.reduce((acc, r) => acc + Math.max(1, ...r.cells.map(c => 1 + c.runs.filter(x => x.br).length)), 0);
  const keepAll = lines <= 42;
  tb.rows.forEach((row, ri) => {
    occupied[ri] = occupied[ri] || [];
    const isBand = (row.cls || '').includes('band');
    const rcls = (row.cls || '').split(/\s+/);
    const gCont = rcls.includes('g'), gNext = rcls.includes('gs');
    const isHd = (row.cls || '').includes('hd');
    const isSub = (row.cls || '').includes('sub');
    const isHeader = headerRun && (isBand || isHd || isSub) && !plain;
    if (!(isBand || isHd || isSub)) headerRun = false;
    let c = 0;
    const cells = [];
    const lastRow = ri === tb.rows.length - 1;
    for (const cell of row.cells) {
      while (occupied[ri][c]) c++;
      const span = cell.colspan, rspan = cell.rowspan;
      for (let rr = 0; rr < rspan; rr++) { occupied[ri + rr] = occupied[ri + rr] || []; for (let cc = 0; cc < span; cc++) occupied[ri + rr][c + cc] = true; }
      const w = colW.slice(c, c + span).reduce((a, b2) => a + b2, 0);
      let fill, color, bold = false, align = AlignmentType.LEFT;
      if (exg) { fill = EXBOX; }
      else if (plain) { fill = undefined; }
      else if (isBand) { fill = NAVY; color = 'FFFFFF'; bold = true; align = AlignmentType.CENTER; }
      else if (isHd || cell.th) { fill = SLATE; color = 'FFFFFF'; bold = true; align = AlignmentType.CENTER; }
      else if (rcls.includes('sub')) { fill = BEIGE; color = NAVY; bold = true; align = AlignmentType.LEFT; }
      else if ((cell.cls || '').includes('lab')) { fill = BEIGE; }
      else { fill = (c === 0 && ncols > 2 && !(tb.cls || '').includes('nolab')) ? BEIGE : LIGHT; }
      if ((cell.cls || '').includes('hl')) fill = BEIGE;
      if (cell.align === 'center') align = AlignmentType.CENTER;
      if (cell.align === 'right') align = AlignmentType.RIGHT;
      const para0 = new Paragraph({
        alignment: align, keepNext: (lastRow && !plain && !!tb.caption) || (keepAll && !lastRow) || gNext, spacing: { before: 0, after: 0, line: 252, lineRule: 'auto' },
        children: runs2(cell.runs, { size: isBand ? size + 1 : size, color, bold }),
      });
      cells.push(new TableCell({
        width: { size: w, type: WidthType.DXA }, columnSpan: span > 1 ? span : undefined, rowSpan: rspan > 1 ? rspan : undefined,
        shading: fill ? { fill, type: ShadingType.CLEAR, color: 'auto' } : undefined,
        margins: exg ? { top: ri === 0 ? 90 : 20, bottom: ri === tb.rows.length - 1 ? 90 : 20, left: 120, right: 120 } : plain ? { top: 30, bottom: 30, left: 60, right: 100 } : { top: (gCont && rspan === 1) ? 0 : 70, bottom: (gNext && rspan === 1) ? 0 : 70, left: 110, right: 110 },
        verticalAlign: VerticalAlign.CENTER,
        borders: plain ? { top: NOB, bottom: NOB, left: NOB, right: NOB }
          : { top: (gCont && rspan === 1) ? NOB : WHITEB, bottom: (gNext && rspan === 1) ? NOB : WHITEB, left: WHITEB, right: WHITEB },
        children: [para0],
      }));
      c += span;
    }
    rows.push(new TableRow({ children: cells, tableHeader: isHeader || undefined, cantSplit: true }));
  });
  return new Table({
    width: { size: width, type: WidthType.DXA }, columnWidths: colW, indent: { size: indent, type: WidthType.DXA },
    layout: TableLayoutType.FIXED, rows,
    borders: plain ? { top: NOB, bottom: NOB, left: NOB, right: NOB, insideHorizontal: NOB, insideVertical: NOB }
      : { top: WHITEB, bottom: WHITEB, left: WHITEB, right: WHITEB, insideHorizontal: WHITEB, insideVertical: WHITEB },
  });
}

function captionPara(tb) {
  const kids = [new TextRun({ text: `Table ${tb.id}${tb.cont ? ' (contd.)' : ''}`, font: FONT, bold: true, color: NAVY, size: 19 }),
    new TextRun({ text: '   ', font: FONT, size: 19 }), ...runs2(tb.caption, { size: 19 })];
  return new Paragraph({
    style: 'TableCaption', spacing: { before: 70, after: 220 },
    children: tb.bm ? [new Bookmark({ id: tb.bm, children: kids })] : kids,
  });
}

function spacer(h = 80) {
  return new Paragraph({ spacing: { before: 0, after: 0, line: h, lineRule: 'exact' }, children: [new TextRun({ text: '', size: 4 })] });
}

// ---------- contents & list of tables
function contentsBlocks() {
  const out = [new Paragraph({ style: 'Heading1', pageBreakBefore: true, children: [new TextRun({ text: 'Contents', font: FONT, size: 36, bold: true, color: NAVY })] })];
  for (const e of tocEntries) {
    const right = { type: TabStopType.RIGHT, position: TEXT_W, leader: 'dot' };
    if (e.level === 1) {
      const kids = e.num ? [new TextRun({ text: e.num, font: FONT, bold: true, color: NAVY, size: 22 }), new TextRun({ children: [new Tab()], size: 22 }),
        new TextRun({ text: e.title, font: FONT, bold: true, color: NAVY, size: 22 })]
        : [new TextRun({ text: e.title, font: FONT, bold: true, color: NAVY, size: 22 })];
      out.push(new Paragraph({
        style: 'TOC1', keepNext: true, tabStops: e.num ? [{ type: TabStopType.LEFT, position: 1250 }, right] : [right],
        spacing: { before: e.ch ? 220 : 120, after: 40 }, indent: { left: e.num ? 1250 : 0, hanging: e.num ? 1250 : 0 },
        children: [new InternalHyperlink({ anchor: e.bm, children: kids }), new TextRun({ children: [new Tab()], size: 22 }), pgRun(e.bm, { size: 22, bold: true })],
      }));
    } else {
      const lead = e.level === 2 ? 340 : 1000;
      const numW = e.level === 2 ? 660 : 820;
      out.push(new Paragraph({
        style: e.level === 2 ? 'TOC2' : 'TOC3', tabStops: [{ type: TabStopType.LEFT, position: lead + numW }, right],
        spacing: { before: 0, after: 20 }, indent: { left: lead + numW, hanging: numW, right: 500 },
        children: [new InternalHyperlink({ anchor: e.bm, children: [new TextRun({ text: e.num || '', font: FONT, size: 20 }), new TextRun({ children: [new Tab()], size: 20 }), new TextRun({ text: e.title, font: FONT, size: 20 })] }),
          new TextRun({ children: [new Tab()], size: 20 }), pgRun(e.bm, { size: 20 })],
      }));
    }
  }
  return out;
}

function tableListBlocks() {
  const out = [new Paragraph({ style: 'Heading1', pageBreakBefore: true, children: [new TextRun({ text: 'List of Tables', font: FONT, size: 36, bold: true, color: NAVY })] })];
  let lastCh = undefined;
  let rows = [];
  const flush = () => {
    if (!rows.length) return;
    const colW = [1000, TEXT_W - 1000 - 700, 700];
    out.push(new Table({
      width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: colW, layout: TableLayoutType.FIXED,
      borders: { top: NOB, bottom: NOB, left: NOB, right: NOB, insideHorizontal: NOB, insideVertical: NOB }, rows,
    }));
    out.push(spacer(120));
    rows = [];
  };
  const cell = (kids, w, opts = {}) => new TableCell({
    width: { size: w, type: WidthType.DXA }, columnSpan: opts.span, borders: { top: NOB, bottom: opts.rule ? { style: BorderStyle.SINGLE, size: 6, color: RULE } : NOB, left: NOB, right: NOB },
    margins: { top: 20, bottom: 20, left: 40, right: 40 },
    children: [new Paragraph({ alignment: opts.align || AlignmentType.LEFT, keepNext: opts.keepNext, spacing: { before: 0, after: 0, line: 252, lineRule: 'auto' }, children: kids })],
  });
  for (const e of tableEntries) {
    const chKey = e.chapter ? e.chapter.ch || e.chapter.title : '';
    if (chKey !== lastCh) {
      flush();
      lastCh = chKey;
      const t = e.chapter.ch ? `Chapter ${e.chapter.ch}  |  ${e.chapter.title}` : e.chapter.title;
      rows.push(new TableRow({ cantSplit: true, children: [cell([new TextRun({ text: t, font: FONT, bold: true, color: NAVY, size: 21 })], TEXT_W, { span: 3, keepNext: true })] }));
      rows.push(new TableRow({ cantSplit: true, children: [
        cell([new TextRun({ text: 'Reference', font: FONT, bold: true, size: 18, color: GREY })], 1000, { rule: true, keepNext: true }),
        cell([new TextRun({ text: 'Title', font: FONT, bold: true, size: 18, color: GREY })], TEXT_W - 1700, { rule: true, keepNext: true }),
        cell([new TextRun({ text: 'p.', font: FONT, bold: true, size: 18, color: GREY })], 700, { rule: true, align: AlignmentType.RIGHT, keepNext: true }),
      ] }));
    }
    rows.push(new TableRow({ cantSplit: true, children: [
      cell([new InternalHyperlink({ anchor: e.bm, children: [new TextRun({ text: e.id, font: FONT, size: 19 })] })], 1000),
      cell(runs2(e.caption, { size: 19 }), TEXT_W - 1700),
      cell([pgRun(e.bm, { size: 19 })], 700, { align: AlignmentType.RIGHT }),
    ] }));
  }
  flush();
  return out;
}

// ---------- title page
function titlePage(b) {
  const spec = {
    t1: { size: 56, bold: true, color: NAVY, before: 2400 }, t2: { size: 40, bold: true, color: NAVY, before: 120 },
    t3: { size: 24, bold: true, color: SLATE, before: 360 }, t4: { size: 28, bold: false, color: NAVY, before: 360, italics: true },
    t5: { size: 24, before: 1800 }, t6: { size: 22, before: 160 }, t7: { size: 20, before: 900 }, t8: { size: 18, before: 1500, color: GREY },
  };
  return b.paras.map(p => {
    const s = spec[p.cls] || { size: 22 };
    return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: s.before || 0, after: 0, line: 276, lineRule: 'auto' },
      children: runs2(p.runs, { size: s.size, bold: s.bold, color: s.color, italics: s.italics }) });
  });
}

// ---------- assemble sections
const sections = [];
let cur = null;
function headerFor(text) {
  return new Header({ children: [new Paragraph({
    alignment: AlignmentType.RIGHT, border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: RULE, space: 4 } },
    children: [new TextRun({ text, font: FONT, size: 17, color: GREY })],
  })] });
}
function footer() {
  return new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
    children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 18, color: GREY })] })] });
}
let firstChapterSeen = false;
function startSection(kind, title, opts = {}) {
  cur = { kind, title, children: [], opts };
  sections.push(cur);
}
const ctx = { indent: X, afterTable: false };
function push(el, isTable = false) {
  if (isTable && cur.lastWasTable) cur.children.push(spacer(100));
  cur.children.push(el);
  cur.lastWasTable = isTable;
  ctx.afterTable = isTable;
}

// short lead-in lines ("Note:", "... as follows:") stay with a following paragraph (not with ex boxes/tables)
for (let k = 0; k + 1 < ast.length; k++) {
  const b = ast[k], nx = ast[k + 1];
  if (b.type !== 'p' || nx.type !== 'p') continue;
  const c = b.cls || '';
  if (c.includes('ix')) continue;
  const plain = (b.runs || []).map(r => r.t || '').join('').trim();
  const n2 = ast[k + 2];
  const nxPlain = (nx.runs || []).map(r => r.t || '').join('').trim();
  const chains = (n2 && (n2.type === 'table' || n2.type === 'ex')) || /[:–]$/.test(nxPlain);
  if (plain.length && plain.length < 90 && /[:–]$/.test(plain) && !chains) b.keepWithNext = true;
  const allBold = (b.runs || []).filter(r => (r.t || '').trim()).every(r => r.b);
  if (plain.length && plain.length < 90 && allBold) b.keepWithNext = true;
}
for (const b of ast) {
  if (b.type === 'titlepage') { startSection('title', ''); titlePage(b).forEach(p => push(p)); continue; }
  if (!cur || cur.kind === 'title') {
    if (b.type !== 'h1' || !b.ch) startSection('front', 'Irish Grammar – The Official Standard');
  }
  if (b.type === 'h1' && b.ch) {
    startSection('chapter', `Chapter ${b.ch}  |  ${plainText(b.runs)}`, { first: !firstChapterSeen });
    firstChapterSeen = true;
  } else if (b.type === 'h1' && (b.cls || '').includes('bm')) {
    startSection('back', plainText(b.runs), { cols: b.cols ? parseInt(b.cols, 10) : undefined });
  }
  if (b.pb !== undefined && b.pb !== null) push(pageMarker(b.pb));
  ctx.indent = ctx.indent || X;
  switch (b.type) {
    case 'pbonly': break;
    case 'img': {
      const buf = fs.readFileSync(require('path').join(process.env.CAIGHDEAN_SRC || require('path').resolve(__dirname, '..', 'source'), b.file));
      const pw = buf.readUInt32BE(16), ph = buf.readUInt32BE(20);
      const wpx = Math.round(b.width / 2.54 * 96), hpx = Math.round(wpx * ph / pw);
      push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 120 },
        children: [new ImageRun({ type: 'png', data: buf, transformation: { width: wpx, height: hpx } })] }));
      break;
    }
    case 'toc': contentsBlocks().forEach(x => push(x, x instanceof Table)); break;
    case 'tablelist': tableListBlocks().forEach(x => push(x, x instanceof Table)); break;
    case 'h1': case 'h2': case 'h3': case 'h4': {
      const first = cur.children.length === 0 || (cur.children.length === 1 && b.pb);
      push(heading(b, first)); ctx.indent = X; break;
    }
    case 'p': push(para(b, ctx)); break;
    case 'ex': push(exBox(b, ctx), true); break;
    case 'table':
      push(dataTable(b, ctx), true);
      if (b.caption && b.id) push(captionPara(b)); else if (b.caption) push(new Paragraph({ children: runs2(b.caption, { size: 19 }) }));
      break;
    default: throw new Error('unknown block ' + b.type);
  }
}

const docSections = sections.map((s) => {
  const props = { type: SectionType.NEXT_PAGE, page: { size: { width: PAGE_W, height: PAGE_H }, margin: MARG } };
  if (s.kind === 'front') props.page.pageNumbers = { start: 1, formatType: NumberFormat.LOWER_ROMAN };
  if (s.kind === 'chapter' && s.opts.first) props.page.pageNumbers = { start: 1, formatType: NumberFormat.DECIMAL };
  if (s.kind === 'chapter' && !s.opts.first) props.page.pageNumbers = { formatType: NumberFormat.DECIMAL };
  if (s.kind === 'back') props.page.pageNumbers = { formatType: NumberFormat.DECIMAL };
  if (s.opts.cols) props.column = { count: s.opts.cols, space: 567, equalWidth: true };
  if (s.lastWasTable) s.children.push(spacer(40));
  const sec = { properties: props, children: s.children };
  if (s.kind !== 'title') { sec.headers = { default: headerFor(s.title) }; sec.footers = { default: footer() }; }
  return sec;
});

const doc = new Document({
  creator: 'Translation', title: 'Irish Grammar: The Official Standard (English translation)',
  description: 'Unofficial English translation of Gramadach na Gaeilge: An Caighdeán Oifigiúil (2017)',
  styles: {
    default: { document: { run: { font: FONT, size: SZ }, paragraph: { spacing: { line: 264 } } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: 36, bold: true, color: NAVY },
        paragraph: { spacing: { before: 0, after: 360 }, keepNext: true, keepLines: true, outlineLevel: 0,
          border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: NAVY, space: 6 } } } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: 26, bold: true, color: NAVY },
        paragraph: { spacing: { before: 300, after: 140 }, keepNext: true, keepLines: true, outlineLevel: 1,
          indent: { left: X, hanging: X }, tabStops: [{ type: TabStopType.LEFT, position: X }] } },
      { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: 23, bold: true, color: NAVY },
        paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, keepLines: true, outlineLevel: 2,
          indent: { left: X + 260, hanging: X + 260 }, tabStops: [{ type: TabStopType.LEFT, position: X + 260 }] } },
      { id: 'SubHeading', name: 'Sub Heading', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: 23, bold: true, color: NAVY },
        paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, keepLines: true,
          indent: { left: X + 260, hanging: X + 260 }, tabStops: [{ type: TabStopType.LEFT, position: X + 260 }] } },
      { id: 'MinorHeading', name: 'Minor Heading', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: 23, bold: true, color: NAVY },
        paragraph: { spacing: { before: 220, after: 100 }, keepNext: true, keepLines: true, indent: { left: X } } },
      { id: 'TableCaption', name: 'Table Caption', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: 19 }, paragraph: { spacing: { before: 70, after: 220 } } },
      { id: 'TOC1', name: 'toc 1', basedOn: 'Normal', next: 'Normal', run: { font: FONT, size: 22 } },
      { id: 'TOC2', name: 'toc 2', basedOn: 'Normal', next: 'Normal', run: { font: FONT, size: 20 } },
      { id: 'TOC3', name: 'toc 3', basedOn: 'Normal', next: 'Normal', run: { font: FONT, size: 20 } },
    ],
  },
  sections: docSections,
});

Packer.toBuffer(doc).then(buf => { fs.writeFileSync(OUT, buf); console.log('wrote', OUT, 'sections', docSections.length, 'toc', tocEntries.length, 'tables', tableEntries.length); });
fs.writeFileSync(OUT.replace(/\.docx$/, '.targets.json'), JSON.stringify({ toc: tocEntries, tables: tableEntries.map(t => ({ id: t.id, bm: t.bm })) }, null, 1));
