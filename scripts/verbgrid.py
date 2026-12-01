"""Extract the data blocks of a conjugation table page into split-row HTML.
Usage: python3 verbgrid.py <pdf> <pdfpage> [ncols]
Prints one <tr class="split" data-fixed="0"> per data block (header lines are reported as comments)."""
import sys, re, subprocess

LABELS = {
    'An tAinm Briathartha': '<b>The Verbal Noun</b>',
    'An Aidiacht Bhriathartha': '<b>The Verbal Adjective</b>',
}
HEADER_WORDS = ('An Aimsir', 'An Modh', 'Láithreach', 'Neamhspleách', 'Spleách', 'Ghnáthláithreach', 'Dearfach', 'Diúltach')


def segs(line):
    return [(m.start(), m.group()) for m in re.finditer(r'\S+(?: \S+)*', line)]


def fmt(text):
    t = text
    if t in LABELS:
        return LABELS[t]
    t = re.sub(r'^sb\. ', '<b><i>aut.</i></b> ', t)
    t = t.replace('’', '’')
    return t


def rows(pdf, page, ncols=4, verbose=False):
    out = []
    txt = subprocess.run(['pdftotext', '-layout', '-f', str(page), '-l', str(page), pdf, '-'], capture_output=True, text=True).stdout
    lines = txt.split('\n')
    blocks, cur = [], None
    for ln in lines:
        if not ln.strip():
            continue
        if re.match(r'\s*Tábla 5', ln) or re.match(r'\s*CAIBIDIL', ln) or re.fullmatch(r'\s*\d+\s*', ln):
            if cur: blocks.append(cur); cur = None
            if verbose: print('<!-- STOP:', ln.strip()[:80], '-->')
            continue
        s = segs(ln)
        first = s[0][1] if s else ''
        if (re.match(r'\(\w+\)', first) and len(first) > 12) or first.startswith('Nóta') or any(len(x[1]) > 60 for x in s) or first.startswith('Tabhair') or re.match(r'^\d+\.\d', first):
            if cur: blocks.append(cur); cur = None
            if verbose: print('<!-- TEXT:', ln.strip()[:60], '-->')
            continue
        if 'An Fhréamh' in ln or (len(s) == 1 and s[0][1] in ('An Aimsir Láithreach', 'Láithreach')):
            if cur: blocks.append(cur); cur = None
            if verbose: print('<!-- HEADER:', ' | '.join(x[1] for x in s), '-->')
            continue
        is_header = all(any(seg[1].startswith(h) or seg[1] in ('Láithreach', 'Ghnáthláithreach', 'Spleách', 'Neamhspleách') for h in HEADER_WORDS) or seg[1] in LABELS for seg in s)
        if is_header and not any(seg[1] in LABELS for seg in s):
            if cur: blocks.append(cur); cur = None
            if verbose: print('<!-- HEADER:', ' | '.join(x[1] for x in s), '-->')
            continue
        if len(s) == 1 and s[0][1].isupper():
            if verbose: print('<!-- VERB:', s[0][1], '-->')
            continue
        if cur is None:
            cur = []
        cur.append(s)
    if cur: blocks.append(cur)
    for b in blocks:
        # column starts from the line with most segments
        ref = max(b, key=len)
        starts = [x[0] for x in ref]
        if len(starts) < ncols:
            # spread guess
            pass
        cols = [[] for _ in range(max(ncols, len(starts)))]
        for k, line in enumerate(b):
            for pos, t in line:
                ci = min(range(len(starts)), key=lambda i: abs(starts[i] - pos))
                while len(cols[ci]) < k:
                    cols[ci].append('')
                cols[ci].append(fmt(t))
        n = len(b)
        for c in cols:
            while len(c) < n:
                c.append('')
        out.append('<tr class="split" data-fixed="0">' + ''.join('<td>' + '<br/>'.join(c) + '</td>' for c in cols) + '</tr>')
    return out


if __name__ == '__main__':
    pdf = sys.argv[1]
    for pg in sys.argv[2:]:
        rs = rows(pdf, int(pg))
        for i, r in enumerate(rs):
            cells = re.findall(r'<td>(.*?)</td>', r)
            print(pg, i, ' | '.join((c.split('<br/>')[0] if c else '-')[:28] for c in cells), '| lines', r.count('<br/>') // max(1, len(cells)) + 1)
