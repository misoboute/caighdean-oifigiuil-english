import sys, pdfplumber, re
pdf = pdfplumber.open(sys.argv[1])
out = open(sys.argv[2], 'w')
for pno in range(int(sys.argv[3]), int(sys.argv[4]) + 1):
    page = pdf.pages[pno - 1]
    W = page.width
    words = page.extract_words(extra_attrs=['fontname', 'size'], keep_blank_chars=False, use_text_flow=False)
    # find column starts by clustering x0 of words
    xs = sorted(set(round(w['x0']) for w in words))
    out.write(f'=== PAGE {pno} width={W:.0f}\n')
    # crude: print histogram of x0 left edges
    from collections import Counter
    c = Counter(round(w['x0'] / 5) * 5 for w in words)
    out.write('x0 hist: ' + ' '.join(f'{k}:{v}' for k, v in sorted(c.items()) if v > 3) + '\n')
out.close()
