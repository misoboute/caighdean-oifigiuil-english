"""Quality checks for the translation.

Usage: python3 scripts/qa.py [built.pdf]

1. every numbered table of the original (Tábla 1A ...) has a table with that data-id in source/tr
2. every section number of the original (1.4.4 ...) appears as a data-num in source/tr
3. no leftover Irish words in the translated (non-italic) prose
4. every example line and the end of every long paragraph can be found in the PDF text
   (default PDF: build/final.pdf, else translation/Caighdean_Oifigiuil_2017_English.pdf)

Known noise: sections 3.1.9-3.1.11 show up as "extra" (the extraction of the original
does not mark them as bold headings); a few paragraph endings are reported as missing
where the PDF text has a line break, a hyphenation or an inline page marker [n] in them.
"""
import glob, json, os, re, subprocess, sys, tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SRC = os.path.join(ROOT, 'source')
BODY_PAGES = range(17, 247)  # PDF pages of chapters 1-11 in the original


def page_texts():
    for f in sorted(glob.glob(os.path.join(SRC, 'pages', 'p*.txt'))):
        yield int(os.path.basename(f)[1:4]), open(f, encoding='utf-8').read()


def tr_text():
    return '\n'.join(open(f, encoding='utf-8').read() for f in sorted(glob.glob(os.path.join(SRC, 'tr', '*.html'))))


def check_tables(tr):
    orig = {m.group(1) for n, t in page_texts() if n >= 17 for m in re.finditer(r'<b>Tábla (\d+[A-Z]+)</b>', t)}
    have = set(re.findall(r'data-id="(\d+[A-Z]+)"', tr))
    key = lambda x: (int(re.match(r'\d+', x).group()), len(x), x)
    print(f'[tables] original {len(orig)}, translation {len(have)}')
    print('  missing:', sorted(orig - have, key=key) or 'none')
    print('  extra:  ', sorted(have - orig, key=key) or 'none')
    return not (orig - have)


def check_sections(tr):
    orig = {m.group(1) for n, t in page_texts() if n in BODY_PAGES
            for m in re.finditer(r'^\s*<b>(\d+\.\d+(?:\.\d+)?)[\s<]', t, re.M)}
    have = set(re.findall(r'data-num="([\d.]+)"', tr))
    key = lambda s: tuple(int(x) for x in s.split('.'))
    print(f'[sections] original {len(orig)}, translation {len(have)}')
    print('  missing:', sorted(orig - have, key=key) or 'none')
    print('  extra:  ', sorted(have - orig, key=key) or 'none')
    return not (orig - have)


def build_ast():
    out = os.path.join(tempfile.mkdtemp(), 'ast.json')
    env = dict(os.environ, CAIGHDEAN_SRC=SRC)
    subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'scripts', 'parse.py'), os.path.join(SRC, 'tr'), out],
                   check=True, env=env, stdout=subprocess.DEVNULL)
    return json.load(open(out, encoding='utf-8'))


def rt(runs, plain_only=False):
    return ''.join(r.get('t', '') for r in (runs or []) if not (plain_only and r.get('i')))


IRISH = re.compile(r'\b(agus|féach|Tabhair faoi deara|Nóta|seachas|nuair|Tábla|Caibidil|ach amháin|i gcás|'
                   r'sa chás|ainmfhocal|aidiacht|briathar|séimhiú|urú|tuiseal|uimhir|iolra|uatha)\b')


def check_irish(ast):
    hits = []
    for i, b in enumerate(ast):
        if b['type'] in ('ex', 'table', 'img', 'toc', 'tablelist', 'titlepage'):
            continue
        txt = rt(b.get('runs'), plain_only=True)
        hits += [(i, b.get('src'), txt[max(0, m.start() - 40): m.end() + 30]) for m in IRISH.finditer(txt)]
    print(f'[irish-in-prose] {len(hits)} hit(s)')
    for h in hits[:30]:
        print('  ', h)
    return not hits


def check_pdf(ast, pdf):
    if not os.path.exists(pdf):
        print(f'[pdf] {pdf} not found, skipped')
        return True
    text = subprocess.run(['pdftotext', pdf, '-'], capture_output=True, text=True, check=True).stdout
    norm = lambda s: re.sub(r'[\s­]+', ' ', s).strip()
    P = norm(text).replace('- ', '-')
    miss, n = [], 0
    for i, b in enumerate(ast):
        if b['type'] == 'ex':
            for line in b['lines']:
                t = norm(rt(line['runs']))
                if len(t) >= 12:
                    n += 1
                    if t[:40] not in P:
                        miss.append((i, b.get('src'), t[:40]))
        elif b['type'] == 'p':
            t = norm(rt(b.get('runs')))
            if len(t) > 60:
                n += 1
                if t[-35:] not in P:
                    miss.append((i, b.get('src'), '…' + t[-35:]))
    print(f'[pdf] checked {n} lines/paragraphs in {os.path.relpath(pdf, ROOT)}, not found: {len(miss)}')
    for m in miss[:40]:
        print('  ', m)
    return True


def main():
    pdf = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'build', 'final.pdf')
    if len(sys.argv) == 1 and not os.path.exists(pdf):
        pdf = os.path.join(ROOT, 'translation', 'Caighdean_Oifigiuil_2017_English.pdf')
    tr = tr_text()
    ok = check_tables(tr) & check_sections(tr)
    ast = build_ast()
    ok &= check_irish(ast)
    check_pdf(ast, pdf)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
