"""Font-aware extraction: one styled, layout-preserving text file per PDF page.
<b>..</b> = semibold/bold (weight >= 574), <i>..</i> = italic. Off-page duplicates and running headers dropped."""
import sys, os, re, pdfplumber

src, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
pdf = pdfplumber.open(src)

def style(fn):
    fn = fn.split('+')[-1]
    m = re.search(r'_(\d{3})_', fn)
    w = int(m.group(1)) if m else 400
    it = '-It' in fn
    return ('b' if w >= 560 else '') + ('i' if it else '')

def printed(p):
    if p >= 29: return str(p - 28)
    roman = ['','i','ii','iii','iv','v','vi','vii','viii','ix','x','xi','xii','xiii','xiv','xv','xvi','xvii','xviii','xix','xx','xxi','xxii','xxiii','xxiv','xxv','xxvi','xxvii','xxviii']
    return roman[p]

CH = 4.4  # pts per character column
for pno, page in enumerate(pdf.pages, start=1):
    W = page.width
    words = page.extract_words(extra_attrs=['fontname', 'size'], keep_blank_chars=False, x_tolerance=1.5)
    words = [w for w in words if 0 <= w['x0'] < W and w['top'] > 30 and not (w['top'] > 625 and re.fullmatch(r'[0-9ivxl]+', w['text']))]
    # cluster into lines
    words.sort(key=lambda w: (round(w['top']), w['x0']))
    lines = []
    for w in words:
        if lines and abs(lines[-1][0] - w['top']) <= 2.5:
            lines[-1][1].append(w)
        else:
            lines.append([w['top'], [w]])
    out = []
    prev_top = None
    for top, ws in lines:
        ws.sort(key=lambda w: w['x0'])
        if prev_top is not None and top - prev_top > 18:
            out.append('')
        prev_top = top
        s = ''
        cur = ''
        last_x1 = None
        for w in ws:
            st = style(w['fontname'])
            col = int((w['x0'] - 50) / CH)
            gap_cols = 0 if last_x1 is None else (w['x0'] - last_x1) / CH
            # close/open style tags
            if st != cur:
                if cur: s += ''.join(f'</{c}>' for c in reversed(cur))
            if last_x1 is not None:
                if gap_cols > 3:
                    s += ' ' * max(3, col - len(re.sub(r'</?[bi]>', '', s)))
                elif gap_cols > 0.3:
                    s += ' '
            else:
                s += ' ' * max(0, col)
            if st != cur:
                if st: s += ''.join(f'<{c}>' for c in st)
                cur = st
            s += w['text']
            last_x1 = w['x1']
        if cur: s += ''.join(f'</{c}>' for c in reversed(cur))
        # merge adjacent identical tags across spaces: </i> <i> -> ' '
        s = re.sub(r'</(b|i)>( ?)<\1>', r'\2', s)
        s = re.sub(r'</i></b>( ?)<b><i>', r'\1', s)
        out.append(s.rstrip())
    txt = '\n'.join(out).replace('', '•').replace('\t', ' ')
    with open(os.path.join(outdir, f'p{pno:03d}.txt'), 'w') as f:
        f.write(f'### PDF page {pno} | original page {printed(pno)}\n{txt}\n')
print('done', len(pdf.pages))
