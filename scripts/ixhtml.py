import json, sys, unicodedata, re
tree = json.load(open(sys.argv[1]))
SUB = {
 'Córas an tSéimhithe': 'Lenition System', 'achoimre': 'summary', 'aibhneacha': 'rivers', 'aidiacht': 'adjective',
 'aidiacht bhriathartha': 'verbal adjective', 'aidiacht cháilíochta': 'qualifying adjective', 'aidiacht rannach': 'distributive adjective',
 'aidiacht shealbhach': 'possessive adjective', 'aidiacht thaispeántach': 'demonstrative adjective', 'aidiacht éiginnte': 'indefinite adjective',
 'aidiachtaí aonsiollacha': 'monosyllabic adjectives', 'ainm briathartha': 'verbal noun', 'ainm cláir': 'name of a programme',
 'ainm comhlachta': 'name of a company', 'ainm cumainn': 'name of a society', 'ainm dílis': 'proper noun',
 'ainmfhocail neamhrialta': 'irregular nouns', 'ainmfhocal': 'noun', 'ainmfhocal cinnte': 'definite noun',
 'ainmfhocal i gcáil aidiachta': 'noun with an adjectival function', 'ainmfhocal éiginnte cáilithe': 'qualified indefinite noun',
 'ainmneach': 'nominative', 'ainmneach iolra': 'nominative plural', 'ainmneach uatha': 'nominative singular',
 'ainmneacha ceana': 'terms of endearment', 'airde an chompáis': 'points of the compass', 'an Córas Lárnach': 'Central System',
 'an ceathrú díochlaonadh': 'fourth declension', 'an chéad díochlaonadh': 'first declension', 'an chéad réimniú': 'first conjugation',
 'an cúigiú díochlaonadh': 'fifth declension', 'an dara díochlaonadh': 'second declension', 'an dara réimniú': 'second conjugation',
 'an fhoirm choibhneasta': 'relative form', 'an fhoirm neamhspleách': 'independent form', 'an fhoirm spleách': 'dependent form',
 'an mhír choibhneasta': 'relative particle', 'an mhír dhiúltach': 'negative particle', 'an mhír ghairmeach': 'vocative particle',
 'an modh foshuiteach': 'subjunctive mood', 'an t-alt': 'article', 'an tríú díochlaonadh': 'third declension', 'arna': '<i>arna</i>',
 'athruithe tosaigh': 'initial mutations', 'bailte': 'towns', 'baininscneach': 'feminine', 'blianta': 'years',
 'breischéim': 'comparative degree', 'brí choincheapúil': 'conceptual meaning', 'brí theibí': 'abstract meaning',
 'bunuimhir': 'cardinal number', 'cainníocht chinnte': 'definite quantity', 'cainníocht éiginnte': 'indefinite quantity',
 'caolú': 'slenderisation', 'chun': '<i>chun</i>', 'cinnte': 'definite', 'clásal breischéime': 'comparative clause',
 'clásal coibhneasta': 'relative clause', 'clásal coibhneasta díreach': 'direct relative clause',
 'clásal coibhneasta indíreach': 'indirect relative clause', 'clásal idiraisnéiseach': 'parenthetical clause', 'codán': 'fraction',
 'coimriú': 'syncopation', 'comhfhocal': 'compound words', 'consan caol': 'slender consonant', 'consan leathan': 'broad consonant',
 'cuspóir ainm bhriathartha': 'object of a verbal noun', 'cáilitheoir': 'qualifier', 'cónaisc': 'conjunctions',
 'córas seanbhunaithe': 'Long-established System', 'córas simplithe': 'Simplified System', 'deicheanna': 'tens', 'dhá': '<i>dhá</i>',
 'dobhriathar': 'adverb', 'dobhriathar a úsáid go haidiachtach': 'adverb used adjectivally', 'dobhriathar ama': 'adverb of time',
 'dobhriathar breischéime': 'comparative adverb', 'dobhriathar cainníochta': 'adverb of quantity', 'dobhriathar ceisteach': 'interrogative adverb',
 'dobhriathar minicíochta': 'adverb of frequency', 'dobhriathar modha': 'adverb of manner', 'dobhriathar treise': 'emphatic adverb',
 'dobhriathar treo': 'adverb of direction', 'dobhriathar áite': 'adverb of place', 'dobhriathra': 'adverbs', 'dá': '<i>dá</i>',
 'dátaí': 'dates', 'déag': '<i>déag</i>', 'díochlaonadh': 'declension', 'feidhm aidiachta': 'adjectival function',
 'feidhm aidiachtach': 'adjectival function', 'feidhm ainmfhocail': 'noun function', 'feidhmeanna': 'functions', 'figiúirí': 'figures',
 'firinscneach': 'masculine', 'firinscneach uatha': 'masculine singular', 'fochlásal': 'subordinate clause',
 'fochlásal réamhfhoclach': 'prepositional subordinate clause', 'foirm': 'form', 'foirm threise': 'emphatic form',
 'foirmeacha cumaisc': 'combined forms', 'foirmeacha neamhrialta': 'irregular forms', 'foirmeacha simplí': 'simple forms',
 'forainmneach ceisteach': 'interrogative pronoun', 'forainmneach pearsanta': 'personal pronoun',
 'forainmneach réamhfhoclach': 'prepositional pronoun', 'forainmneach réamhthagrach': 'proleptic pronoun',
 'forainmneach taispeántach': 'demonstrative pronoun', 'frásaí ilfhoclacha áirithe': 'certain multi-word phrases',
 'fréamhacha aonsiollacha': 'monosyllabic roots', 'fréamhacha ilsiollacha': 'polysyllabic roots', 'féilte': 'festivals',
 'gairmeach': 'vocative', 'gairmeach iolra': 'vocative plural', 'gairmeach uatha': 'vocative singular', 'gan an t-alt': 'without the article',
 'ginideach': 'genitive', 'ginideach rannaíoch': 'partitive genitive', 'ginideach uatha': 'genitive singular', 'i gcumasc': 'in combination',
 'i gcúrsaí tomhais': 'in matters of measurement', 'i ndiaidh ní': 'after <i>ní</i>', 'iartheachtaí': 'resumptive pronoun',
 'inscne': 'gender', 'iolra': 'plural', 'laethanta na seachtaine': 'days of the week', 'lagiolraí': 'weak plurals',
 'leaganacha iolra': 'plural forms', 'leathnú': 'broadening', 'leis an alt': 'with the article', 'malartú': 'vowel change',
 'maoluimhir': 'abstract number', 'modh foshuiteach': 'subjunctive mood', 'muid': '<i>muid</i>', 'má': '<i>má</i>',
 'má agus nuair': '<i>má</i> and <i>nuair</i>', 'míonna na bliana': 'months of the year', 'mír/réimír threise': 'emphatic particle/prefix',
 'neamhrialta': 'irregular verbs', 'neamhspleách': 'independent form', 'ná': '<i>ná</i>', 'orduimhir': 'ordinal number',
 'paidreacha': 'prayers', 'príomhchlásal': 'main clause', 'roisc chatha': 'battle cries', 'réamhfhocail': 'prepositions',
 'réamhfhocal': 'preposition', 'réamhfhocal comhshuite': 'compound preposition', 'réamhtheachtaí': 'antecedent', 'réigiúin': 'regions',
 'réimír threise': 'emphatic prefix', 'sléibhte': 'mountains', 'spleách': 'dependent form', 'séimhiú': 'lenition',
 'tabharthach rannaíoch': 'partitive dative', 'teangacha': 'languages', 'teideal duine': 'personal titles', 'teidil oifige': 'titles of office',
 'teidil ranna rialtais': 'titles of government departments', 'thú': '<i>thú</i>', 'tinnis': 'illnesses', 'tréaniolraí': 'strong plurals',
 'tuiseal': 'case', 'tíortha': 'countries', 'uatha': 'singular', 'uimhir': 'number', 'uimhir dheachúlach': 'decimal number',
 'uimhir phearsanta': 'personal number', 'urú': 'eclipsis', 'Éire': '<i>Éire</i>', 'éiginnte': 'indefinite', 'úsáid dháileach': 'distributive use',
}
MAIN = {
 'acrainm': 'acronym', 'aidiacht': 'adjective', 'ainm briathartha': 'verbal noun', 'ainmfhocal': 'noun',
 'ainmfhocal san iolra a chríochnaíonn ar chonsan caol': 'plural noun ending in a slender consonant', 'ainmneach': 'nominative',
 'ainmneach in ionad an ghinidigh': 'nominative instead of the genitive', 'an t-alt': 'article', 'an chopail': 'copula',
 'an clásal coibhneasta': 'relative clause', 'athruithe tosaigh': 'initial mutations', 'briathar': 'verb',
 'consan caol': 'slender consonant', 'consan inséimhithe': 'lenitable consonant', 'consan inuraithe': 'eclipsable consonant',
 'cuspóireach': 'accusative', 'de chuid': '<i>de chuid</i>', 'dobhriathar': 'adverb', 'fleiscín': 'hyphen', 'forainmneach': 'pronoun',
 'gach': '<i>gach</i>', 'gairmeach': 'vocative', 'ginideach': 'genitive', 'giorrúchán': 'abbreviation', 'logainmneacha': 'place names',
 'lúibíní': 'brackets', 'réamhfhocal': 'preposition', 'séimhiú i ndiaidh ainmfhocal baininscneach': 'lenition after feminine nouns',
 'séimhiú i ndiaidh ainmfhocal san iolra a chríochnaíonn ar chonsan caol': 'lenition after plural nouns ending in a slender consonant',
 'sloinnte': 'surnames', 'tabharthach': 'dative', 'uimhir': 'numbers',
}
def key(s):
    s = re.sub(r'<[^>]+>', '', s).lower()
    s = re.sub(r'^(the|a|an) ', '', s) if not s.startswith(('an t-', 'a ')) or True else s
    s = unicodedata.normalize('NFD', s)
    return ''.join(c for c in s if not unicodedata.combining(c))
missing = set()
out = []
for m in tree:
    en = MAIN.get(m['ga'])
    if en is None: missing.add(('MAIN', m['ga'])); continue
    subs = []
    for s in m['subs']:
        se = SUB.get(s['ga'])
        if se is None: missing.add(('SUB', s['ga'])); continue
        subs.append((key(se), se, s['pages']))
    subs.sort()
    out.append((key(en), en, m['ga'], m['pages'], subs))
if missing:
    print('MISSING', missing); sys.exit(1)
out.sort()
html = ['<h1 class="bm" data-cols="2">Index</h1>', '<pb n="221"/>',
        '<p class="tnote">[Translator’s note: the page numbers in this Index refer to the pages of the Irish original, which are marked in square brackets throughout this translation. The entries have been translated and rearranged in English alphabetical order; the Irish heading is given in brackets after each main entry.]</p>']
letter = None
for k, en, ga, pages, subs in out:
    L = k[0].upper()
    if L != letter:
        html.append(f'<p class="ixl">{L}</p>'); letter = L
    head = f'<b>{en}</b>' if '<i>' in en else f'<b>{en}</b> (<i>{ga}</i>)'
    html.append(f'<p class="ix1">{head}: {pages}</p>')
    for _, se, sp in subs:
        html.append(f'<p class="ix2"><b>{se}</b> {sp}</p>')
open(sys.argv[2], 'w').write('\n'.join(html) + '\n')
print(len(out), 'main', sum(len(o[4]) for o in out), 'subs')
