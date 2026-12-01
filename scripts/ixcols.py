import sys, pdfplumber
pdf = pdfplumber.open(sys.argv[1])
out = open(sys.argv[2], 'w')
for pno in range(int(sys.argv[3]), int(sys.argv[4]) + 1):
    page = pdf.pages[pno - 1]
    odd = pno % 2 == 1
    bounds = [(0, 205), (205, 372), (372, 595)] if odd else [(0, 220), (220, 387), (387, 595)]
    for ci, (x0, x1) in enumerate(bounds):
        crop = page.crop((x0, 60, x1, page.height - 40))
        words = crop.extract_words(extra_attrs=['fontname', 'size'])
        lines = []
        for w in sorted(words, key=lambda w: (round(w['top']), w['x0'])):
            if lines and abs(lines[-1][0] - w['top']) < 3:
                lines[-1][1].append(w)
            else:
                lines.append([w['top'], [w]])
        if not words:
            continue
        cmin = min(w['x0'] for w in words)
        out.write(f'=== PAGE {pno} COL {ci+1}\n')
        for top, ws in lines:
            ws.sort(key=lambda w: w['x0'])
            ind = int(round((ws[0]['x0'] - cmin) / 7))
            txt = ''
            for w in ws:
                b = 'Bold' in w['fontname'] or '700' in w['fontname'] or 'Semibold' in w['fontname'] or '574' in w['fontname'] or '580' in w['fontname']
                it = 'It' in w['fontname']
                t = w['text']
                if it: t = '<i>' + t + '</i>'
                if b: t = '<b>' + t + '</b>'
                txt += t + ' '
            txt = txt.replace('</b> <b>', ' ').replace('</i> <i>', ' ')
            out.write(f'{ind:2d}| {txt.strip()}\n')
out.close()
