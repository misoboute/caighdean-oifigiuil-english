import sys, pdfplumber, collections
pdf = pdfplumber.open(sys.argv[1])
for pno in [int(x) for x in sys.argv[2:]]:
    page = pdf.pages[pno-1]
    words = page.extract_words(extra_attrs=['fontname','size'], keep_blank_chars=False, use_text_flow=True)
    print('=== page', pno)
    for w in words[:400]:
        print(f"{w['top']:.0f}\t{w['x0']:.0f}\t{w['fontname'].split('+')[-1]}\t{w['size']:.1f}\t{w['text']}")
