import json, re, sys, unicodedata
ents = json.load(open(sys.argv[1]))
# ---- repair the parse: merge multi-line terms, fix levels
items = []
pend = None
for e in ents:
    if 'letter' in e:
        continue
    term = e['term'].replace('<i>:</i>', ':').strip()
    main = e['main'] or term.endswith(':')
    term = term.rstrip(':').strip()
    pages = re.sub(r'–\s+', '–', e['pages']).strip()
    if pend is not None:
        term = pend['term'] + ' ' + term
        lvl = pend['lvl']
        pend = None
    else:
        lvl = e['lvl']
    if not pages:
        pend = {'term': term, 'lvl': lvl}
        continue
    if lvl == 0 and not main:
        main = term in ('gach', 'ainmfhocal san iolra a chríochnaíonn ar chonsan caol',
                        'ainmneach in ionad an ghinidigh',
                        'séimhiú i ndiaidh ainmfhocal baininscneach',
                        'séimhiú i ndiaidh ainmfhocal san iolra a chríochnaíonn ar chonsan caol')
    items.append({'main': main, 'term': term, 'pages': pages})
tree = []
for it in items:
    if it['main']:
        tree.append({'ga': it['term'], 'pages': it['pages'], 'subs': []})
    else:
        tree[-1]['subs'].append({'ga': it['term'], 'pages': it['pages']})
json.dump(tree, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
for t in tree:
    print('*', t['ga'], '|', t['pages'])
    for s in t['subs']:
        print('    -', s['ga'], '|', s['pages'])
