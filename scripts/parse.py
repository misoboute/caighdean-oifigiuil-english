"""Parse the translation chunks (restricted HTML) into a JSON AST for the docx builder.
Usage: python3 -I parse.py <tr_dir> <out.json>"""
import sys, os, re, json, glob
from html.parser import HTMLParser

INLINE_FLAGS = {'b': 'b', 'strong': 'b', 'i': 'i', 'em': 'i', 'sup': 'sup', 'u': 'u'}


class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self.flags = {'b': 0, 'i': 0, 'sup': 0, 'u': 0}
        self.cur = None          # current runs container (list) for text
        self.block = None        # current block dict
        self.pending_pb = None
        self.table = None
        self.row = None
        self.cell = None
        self.ex = None
        self.title = None
        self.span_cls = []
        self.src = ''

    # ---- helpers
    def attach_pb(self, blk):
        if self.pending_pb is not None:
            blk['pb'] = self.pending_pb
            self.pending_pb = None

    def new_runs(self):
        self.cur = []
        return self.cur

    def add_text(self, text):
        if self.cur is None:
            if text.strip():
                raise ValueError(f'{self.src}: stray text outside block: {text.strip()[:60]!r} at {self.getpos()}')
            return
        text = re.sub(r'\s+', ' ', text)
        if not text:
            return
        run = {'t': text}
        for k, v in self.flags.items():
            if v:
                run[k] = True
        if 'pgdemo' in self.span_cls:
            run['pgdemo'] = True
        self.cur.append(run)

    # ---- tags
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get('class', '') or ''
        if tag in INLINE_FLAGS:
            self.flags[INLINE_FLAGS[tag]] += 1
            return
        if tag == 'span':
            self.span_cls.append(cls)
            return
        if tag == 'br':
            if self.cur is not None:
                self.cur.append({'br': True})
            return
        if tag == 'pb':
            n = a.get('n')
            if self.cur is not None and self.block is not None and self.block.get('type') not in ('table',):
                self.cur.append({'pb': n})
            elif self.cell is not None:
                self.cell['runs'].append({'pb': n})
            elif self.table is not None:
                self.table_pb = n
            else:
                self.pending_pb = n
            return
        if tag == 'img':
            blk = {'type': 'img', 'file': a.get('src'), 'width': float(a.get('data-width', '14'))}
            self.attach_pb(blk)
            self.blocks.append(blk)
            return
        if tag in ('toc', 'tablelist'):
            blk = {'type': tag}
            self.attach_pb(blk)
            self.blocks.append(blk)
            return
        if tag == 'div' and 'titlepage' in cls:
            self.title = {'type': 'titlepage', 'paras': []}
            self.blocks.append(self.title)
            return
        if tag == 'div' and 'ex' in cls.split():
            self.ex = {'type': 'ex', 'lines': [], 'level': a.get('data-level')}
            self.attach_pb(self.ex)
            self.blocks.append(self.ex)
            return
        if tag == 'div':
            return
        if tag in ('h1', 'h2', 'h3', 'h4'):
            blk = {'type': tag, 'cls': cls, 'num': a.get('data-num'), 'ch': a.get('data-ch'),
                   'toc': a.get('data-toc'), 'cols': a.get('data-cols'), 'runs': self.new_runs()}
            self.attach_pb(blk)
            self.block = blk
            self.blocks.append(blk)
            return
        if tag == 'p':
            if self.title is not None:
                para = {'cls': cls, 'runs': self.new_runs()}
                self.title['paras'].append(para)
                self.block = para
                return
            if self.ex is not None:
                line = {'runs': self.new_runs(), 'indent': a.get('data-indent')}
                if self.pending_pb is not None:
                    line['runs'].append({'pb': self.pending_pb}); self.pending_pb = None
                self.ex['lines'].append(line)
                self.block = line
                return
            if self.cell is not None:  # paragraph inside a cell -> treat as line break separated
                if self.cell['runs']:
                    self.cell['runs'].append({'br': True})
                return
            blk = {'type': 'p', 'cls': cls, 'num': a.get('data-num'), 'label': a.get('data-label'),
                   'level': a.get('data-level'), 'indent': a.get('data-indent'), 'align': a.get('data-align'),
                   'runs': self.new_runs()}
            self.attach_pb(blk)
            self.block = blk
            self.blocks.append(blk)
            return
        if tag == 'table':
            self.table = {'type': 'table', 'cls': cls, 'id': a.get('data-id'), 'cont': a.get('data-cont'),
                          'widths': [float(x) for x in a.get('data-widths', '').split(',') if x.strip()],
                          'caption': None, 'rows': [], 'fs': a.get('data-fs'), 'align': a.get('data-align')}
            self.attach_pb(self.table)
            self.blocks.append(self.table)
            self.block = self.table
            return
        if tag == 'caption':
            self.table['caption'] = self.new_runs()
            return
        if tag == 'tr':
            self.row = {'cls': cls, 'cells': [], 'fixed': a.get('data-fixed')}
            self.table['rows'].append(self.row)
            return
        if tag in ('td', 'th'):
            self.cell = {'th': tag == 'th', 'cls': cls, 'colspan': int(a.get('colspan', 1)),
                         'rowspan': int(a.get('rowspan', 1)), 'align': a.get('data-align'), 'runs': []}
            if getattr(self, 'table_pb', None) is not None:
                self.cell['runs'].append({'pb': self.table_pb}); self.table_pb = None
            self.row['cells'].append(self.cell)
            self.cur = self.cell['runs']
            return
        raise ValueError(f'{self.src}: unknown tag <{tag}> at {self.getpos()}')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in INLINE_FLAGS:
            self.flags[INLINE_FLAGS[tag]] -= 1
            return
        if tag == 'span':
            self.span_cls.pop()
            return
        if tag in ('br', 'pb', 'toc', 'tablelist', 'img'):
            return
        if tag in ('h1', 'h2', 'h3', 'h4', 'p'):
            if self.cell is not None and tag == 'p':
                return
            self.cur = None
            self.block = None
            return
        if tag == 'div':
            if self.ex is not None:
                self.ex = None
            elif self.title is not None:
                self.title = None
            return
        if tag == 'caption':
            self.cur = None
            return
        if tag in ('td', 'th'):
            self.cell = None
            self.cur = None
            return
        if tag == 'tr':
            self.row = None
            return
        if tag == 'table':
            self.table = None
            self.block = None
            return

    def handle_data(self, data):
        self.add_text(data)


def clean_runs(runs):
    """trim leading/trailing spaces at paragraph edges and around <br>"""
    out = []
    for r in runs:
        if 't' in r and out and 't' in out[-1] and all(out[-1].get(k) == r.get(k) for k in ('b', 'i', 'sup', 'u', 'pgdemo')):
            out[-1]['t'] += r['t']
        else:
            out.append(dict(r))
    # collapse double spaces across runs
    for j in range(1, len(out)):
        if 't' in out[j] and 't' in out[j - 1] and out[j - 1]['t'].endswith(' ') and out[j]['t'].startswith(' '):
            out[j]['t'] = out[j]['t'].lstrip(' ')

    def strip_edge(seq, left=True):
        idxs = range(len(seq)) if left else range(len(seq) - 1, -1, -1)
        for k in idxs:
            r = seq[k]
            if 'br' in r:
                return
            if 'pb' in r:
                continue
            if 't' in r:
                r['t'] = r['t'].lstrip(' ') if left else r['t'].rstrip(' ')
                if r['t']:
                    return
    strip_edge(out, True)
    strip_edge(out, False)
    for k, r in enumerate(out):
        if 'br' in r:
            # strip around br
            for j in range(k - 1, -1, -1):
                if 't' in out[j]:
                    out[j]['t'] = out[j]['t'].rstrip(' ')
                    if out[j]['t']:
                        break
                elif 'br' in out[j]:
                    break
            for j in range(k + 1, len(out)):
                if 't' in out[j]:
                    out[j]['t'] = out[j]['t'].lstrip(' ')
                    if out[j]['t']:
                        break
                elif 'br' in out[j]:
                    break
    return [r for r in out if not ('t' in r and r['t'] == '')]


def walk_clean(blocks):
    for b in blocks:
        if 'runs' in b:
            b['runs'] = clean_runs(b['runs'])
        if b.get('type') == 'titlepage':
            for p in b['paras']:
                p['runs'] = clean_runs(p['runs'])
        if b.get('type') == 'ex':
            for l in b['lines']:
                l['runs'] = clean_runs(l['runs'])
        if b.get('type') == 'table':
            if b['caption']:
                b['caption'] = clean_runs(b['caption'])
            for r in b['rows']:
                for c in r['cells']:
                    c['runs'] = clean_runs(c['runs'])


def split_lines(runs):
    lines, cur = [], []
    for r in runs:
        if 'br' in r:
            lines.append(cur); cur = []
        else:
            cur.append(r)
    lines.append(cur)
    return lines


TEXT_W_PT = 481.9


def run_len(runs):
    return sum(len(r.get('t', '')) for r in runs)


def expand_split_rows(tb):
    """<tr class="split" data-fixed="k">: cells after the first k hold stacked lines (<br/>).
    k == 0: the row is expanded into one table row per line (grouped rows 'g'/'gs': no inner borders), so
    columns stay aligned whatever wraps.  k >= 1: the first k cells span the group; lines are kept stacked
    in single cells and padded with blank lines where a wrap is predicted."""
    tot = sum(tb['widths']) or 1
    colpt = [TEXT_W_PT * w / tot - 11 for w in tb['widths']] if tb['widths'] else None
    out_rows = []
    for row in tb['rows']:
        if 'split' not in (row.get('cls') or '').split():
            out_rows.append(row)
            continue
        k = int(row.get('fixed') or 1)
        base_cls = (row.get('cls') or '').replace('split', '').strip()
        cidx, c = [], 0
        for cell in row['cells']:
            cidx.append(c); c += cell['colspan']
        rest = list(range(k, len(row['cells'])))
        split = {i: split_lines(row['cells'][i]['runs']) for i in rest}
        n = max(len(v) for v in split.values())
        if k == 0:
            for j in range(n):
                cls = (base_cls + (' g' if j > 0 else '') + (' gs' if j < n - 1 else '')).strip()
                cells = [dict(row['cells'][i], runs=(split[i][j] if j < len(split[i]) else []), rowspan=1) for i in rest]
                out_rows.append({'cls': cls, 'cells': cells})
            continue

        def wraps(i, line):
            if not colpt:
                return 1
            cell = row['cells'][i]
            avail = sum(colpt[cidx[i]:cidx[i] + cell['colspan']])
            need = run_len(line) * 4.6
            return max(1, int(-(-need // max(avail, 1))))
        out = {i: [] for i in rest}
        for j in range(n):
            w = {i: (wraps(i, split[i][j]) if j < len(split[i]) else 1) for i in rest}
            m = max(w.values())
            for i in rest:
                line = split[i][j] if j < len(split[i]) else []
                out[i].append(line)
                for _ in range(m - w[i]):
                    out[i].append([])
        for i in rest:
            runs = []
            for j, line in enumerate(out[i]):
                if j:
                    runs.append({'br': True})
                runs.extend(line)
            row['cells'][i]['runs'] = runs
        out_rows.append(row)
    tb['rows'] = out_rows


_VB_CACHE = {}


def expand_vb(text):
    """<vb p="99" b="5"/> -> conjugation block row extracted from the source PDF page"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import verbgrid

    src_dir = os.environ.get('CAIGHDEAN_SRC') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'source')
    cache_file = os.path.join(src_dir, 'vbcache.json')
    if not _VB_CACHE and os.path.exists(cache_file):
        _VB_CACHE.update({int(k): v for k, v in json.load(open(cache_file)).items()})

    def rep(m):
        pg, blk = int(m.group(1)), int(m.group(2))
        if pg not in _VB_CACHE:
            raise ValueError(f'page {pg} not in verb cache')
        row = _VB_CACHE[pg][blk]
        if m.group(3):  # last cell spans N columns
            k = row.rfind('<td>')
            row = row[:k] + f'<td colspan="{m.group(3)}">' + row[k + 4:]
        return row
    return re.sub(r'<vb p="(\d+)" b="(\d+)"(?: ls="(\d+)")?\s*/>', rep, text)


def main():
    trdir, out = sys.argv[1], sys.argv[2]
    allblocks = []
    for f in sorted(glob.glob(os.path.join(trdir, '*.html'))):
        p = P()
        p.src = os.path.basename(f)
        p.feed(expand_vb(open(f, encoding='utf-8').read()))
        p.close()
        if p.pending_pb is not None:
            allblocks.append({'type': 'pbonly', 'pb': p.pending_pb})
        for b in p.blocks:
            b['src'] = p.src
        allblocks.extend(p.blocks)
        if any(p.flags.values()):
            raise ValueError(f'{p.src}: unbalanced inline tags {p.flags}')
    walk_clean(allblocks)
    for b in allblocks:
        if b.get('type') == 'table':
            expand_split_rows(b)
    json.dump(allblocks, open(out, 'w'), ensure_ascii=False, indent=0)
    from collections import Counter
    print('blocks', len(allblocks), Counter(b['type'] for b in allblocks))


if __name__ == '__main__':
    main()
