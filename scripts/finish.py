"""Post-processing for the docx:
  fields  <in.docx> <pages.json> <out.docx>   replace §PG:bm§ placeholders by PAGEREF fields (cached numbers)
  pdf     <in.docx> <outdir>                  convert to PDF with LibreOffice (bookmarks -> named destinations)
  pages   <in.pdf> <pages.json>               read named destinations, compute printed page labels
"""
import sys, os, re, json, zipfile, shutil
import subprocess
# Optional: a directory containing an 'office/soffice.py' helper (sandboxed LibreOffice runner).
# Without it, plain `soffice` from PATH is used.
if os.environ.get('SOFFICE_HELPER_DIR'):
    sys.path.insert(0, os.environ['SOFFICE_HELPER_DIR'])


def roman(n):
    vals = [(1000, 'm'), (900, 'cm'), (500, 'd'), (400, 'cd'), (100, 'c'), (90, 'xc'), (50, 'l'), (40, 'xl'), (10, 'x'), (9, 'ix'), (5, 'v'), (4, 'iv'), (1, 'i')]
    s = ''
    for v, r in vals:
        while n >= v:
            s += r; n -= v
    return s


def fields(src, pages_json, dst):
    pages = json.load(open(pages_json)) if os.path.exists(pages_json) else {}
    zin = zipfile.ZipFile(src)
    xml = zin.read('word/document.xml').decode('utf-8')
    pat = re.compile(r'<w:r>(<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)?<w:t(?: [^>]*)?>§PG:([A-Za-z0-9_]+)§</w:t></w:r>', re.S)
    missing = []

    def rep(m):
        rpr = m.group(1) or ''
        bm = m.group(2)
        val = pages.get(bm)
        if val is None:
            missing.append(bm); val = '000'
        return (f'<w:r>{rpr}<w:fldChar w:fldCharType="begin"/></w:r>'
                f'<w:r>{rpr}<w:instrText xml:space="preserve"> PAGEREF {bm} \\h </w:instrText></w:r>'
                f'<w:r>{rpr}<w:fldChar w:fldCharType="separate"/></w:r>'
                f'<w:r>{rpr}<w:t>{val}</w:t></w:r>'
                f'<w:r>{rpr}<w:fldChar w:fldCharType="end"/></w:r>')
    xml, n = pat.subn(rep, xml)
    left = xml.count('§PG:')
    zout = zipfile.ZipFile(dst + '.tmp', 'w', zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        if item.filename.endswith('/'):
            continue
        data = zin.read(item.filename)
        if item.filename == 'word/document.xml':
            data = xml.encode('utf-8')
        zout.writestr(item.filename, data)
    zout.close()
    os.replace(dst + '.tmp', dst)
    print(f'fields: replaced {n}, unreplaced placeholders {left}, missing page numbers {len(missing)}')


def pdf(src, outdir):
    try:
        from office.soffice import run_soffice
    except ImportError:
        def run_soffice(args, **kw):
            return subprocess.run([os.environ.get('SOFFICE', 'soffice')] + args, **kw)
    filt = 'pdf:writer_pdf_Export:{"ExportBookmarksToPDFDestination":{"type":"boolean","value":"true"},"ExportBookmarks":{"type":"boolean","value":"true"}}'
    r = run_soffice(['--headless', '--convert-to', filt, '--outdir', outdir, src], capture_output=True, text=True, timeout=900)
    print(r.stdout[-500:], r.stderr[-500:])


def pages(src_pdf, out_json):
    from pypdf import PdfReader
    rd = PdfReader(src_pdf)
    nd = rd.named_destinations
    idx = {}
    for name, dest in nd.items():
        try:
            idx[name.lstrip('/')] = rd.get_destination_page_number(dest)
        except Exception:
            pass
    if 'ch1' not in idx:
        print('WARNING: ch1 not found; names sample:', list(idx)[:10])
    first = idx.get('ch1', 10**9)
    labels = {}
    for name, p in idx.items():
        labels[name] = str(p - first + 1) if p >= first else roman(p)  # title page = index 0, front matter i.. from index 1
    json.dump(labels, open(out_json, 'w'), indent=0)
    print('pages: destinations', len(idx), 'total pages', len(rd.pages), 'first chapter page index', first)


if __name__ == '__main__':
    cmd = sys.argv[1]
    {'fields': lambda: fields(*sys.argv[2:5]), 'pdf': lambda: pdf(*sys.argv[2:4]), 'pages': lambda: pages(*sys.argv[2:4])}[cmd]()
