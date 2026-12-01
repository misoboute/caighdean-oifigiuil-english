import sys, re, json
lines = open(sys.argv[1]).read().split('\n')
entries = []
for ln in lines:
    if not ln.strip() or ln.startswith('==='):
        continue
    ind, txt = ln.split('|', 1)
    ind = int(ind); txt = txt.strip()
    txt = re.sub(r'\s*<b>–</b>\s*', '–', txt)
    txt = re.sub(r'\s*–\s*', '–', txt)
    if txt in ('<b>AN tINNÉACS</b>',):
        continue
    if re.fullmatch(r'<b>[A-ZÁÉÍÓÚ]</b>', txt):
        entries.append({'letter': txt[3:-4]}); continue
    m = re.match(r'<b>(.*?)</b>\s*(.*)$', txt)
    if m and not re.match(r'^[\d–, ]+$', m.group(1)):
        term, rest = m.group(1).strip(), m.group(2).strip()
        main = term.endswith(':')
        entries.append({'lvl': ind, 'term': term.rstrip(':'), 'main': main, 'pages': rest})
    else:
        entries[-1]['pages'] = (entries[-1]['pages'] + ' ' + txt).strip()
json.dump(entries, open(sys.argv[2], 'w'), ensure_ascii=False, indent=0)
for e in entries:
    if 'letter' in e: print('##', e['letter'])
    else: print(('  ' * (e['lvl'] // 2)) + ('*' if e['main'] else '') + e['term'] + ' | ' + e['pages'])
