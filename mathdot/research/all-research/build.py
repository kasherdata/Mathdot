#!/usr/bin/env python3
"""Rebuild ALL_RESEARCH.md and the topic pages from every branch of this repository.

    git fetch origin
    python3 mathdot/research/all-research/build.py            # rebuild the pages
    python3 mathdot/research/all-research/build.py --new      # only list studies nobody has written an entry for

A study is a folder under mathdot/research or mathdot/checks, on any branch. The short text for each
study is one line in entries.tsv, written by hand:

    key|topic|scope|status|what it is and what came out

key: the folder below mathdot/research (checks: "c/" and the folder below mathdot/checks).
scope: A = any engine, G = only Godot. The topics and statuses are listed below.
A study without a line still appears, on the page new.md, with its own title and opening sentences.
Needs only Python 3 and git. In a clone made with --filter=blob:none the first run fetches the notes.
"""
import argparse, collections, math, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
URL = 'https://github.com/kasherdata/Mathdot'
MAIN = 'mathdot-4.8'
TOPICS = collections.OrderedDict([
    ('gi', ('bounced-light', 'Bounced light, sky, fog and light probes')),
    ('shadow', ('shadows', 'Shadows')),
    ('refl', ('reflections', 'Reflections, glass and gems')),
    ('mat', ('materials', 'Materials and highlights')),
    ('tex', ('textures', 'Textures, mipmaps, cutouts and compression')),
    ('aa', ('antialiasing', 'Antialiasing and stable pictures')),
    ('geo', ('geometry', 'Geometry, relief and detail levels')),
    ('char', ('characters', 'Skin, hair, eyes and cloth')),
    ('nature', ('nature', 'Water, plants, weather, particles and fire')),
    ('post', ('camera', 'Camera, blur, exposure and color')),
    ('anim', ('animation', 'Animation, rigging and skinning')),
    ('phys', ('physics', 'Physics and collision')),
    ('perf', ('speed', 'Speed')),
    ('math', ('math', 'General math')),
    ('tool', ('tools', 'Tools, tests and agent work')),
    ('src', ('sources', 'Reading lists of math sources'))])
STATUS = collections.OrderedDict([
    ('merged', ('Built', 'in the main branch; often behind a switch that starts off')),
    ('branch', ('On a branch', 'code exists on a review branch, not in the main branch')),
    ('gpu', ('Ran on a graphics card', 'a test on real hardware, not an engine feature')),
    ('paper', ('Works on paper', 'math or a processor test holds up; never proven in a running game')),
    ('idea', ('Idea', 'written down, not tested')),
    ('minor', ('Right but tiny', 'correct, but the gain is too small to see or matter')),
    ('known', ('Record', 'a review, control test or note, not a new method')),
    ('failed', ('Failed', 'tried and dropped, or an ordinary way is better'))])
GROUPS = {'frontier-rendering-labs', 'offline-gpu-math-workshop', 'public-math-collections',
          'google-math-corpus-inventory', 'bosun-mathlab', 'photorealism-frontier', 'picture-quality'}
READING = re.compile(r'source-intake|public-math-collections|corpus-inventory($|/(formal-papers|paperlib|metadata))|openai-(body|deep)|lib-intake|corpus-register|body-intake|body-screen|source-completion|-screen$|technique-index|formal-math-audit|public-proof-intake')
# Sentences with these words are never quoted: other people's engines, private games, people and machines.
PRIVATE = re.compile(r'(?i)unreal|\bepic\b|lumen|nanite|palace|harbou?r|village|siege|arpg|kronkputer|\bhero|\bfoes?\b|party trial|private|\bowner|\basad\b|\buser\b|users?\'s?\b|cloud claude|\bboard\b|real[- ]game|the game\b|diablo')
DULL = re.compile(r'(?i)^(ai disclosure|research[- ]only|branch|base|author|date|last updated|source pin|engine pin|pin|status|disposition|no engine|run |main #|canonical|prior canonical|primary)|blob|\bpinned\b|\bpin\b|sha256|commit #|^\W*#')


def git(*args, data=None):
    env = dict(os.environ)
    r = subprocess.run(['git', *args], input=data, capture_output=True, env=env)
    if r.returncode:
        sys.exit('git %s failed: %s' % (args[0], r.stderr.decode('utf8', 'replace')[-500:]))
    return r.stdout


def folder_key(path):
    s = path.split('/')
    if len(s) < 4 or s[1] not in ('research', 'checks') or s[2] in ('all-research',):
        return None
    n = 4 if s[2] in GROUPS and len(s) > 4 else 3
    return ('c/' if s[1] == 'checks' else '') + '/'.join(s[2:n]), '/'.join(s[:n])


def scan():
    refs = []
    for line in git('for-each-ref', 'refs/remotes/origin', '--format=%(refname:lstrip=3)%09%(objectname)%09%(committerdate:short)').decode().splitlines():
        name, oid, date = line.split('\t')
        if name != 'HEAD':
            refs.append((name != MAIN, date, name, oid))
    refs.sort()
    studies, want, seen = {}, {}, set()
    for notmain, date, name, oid in refs:
        if oid in seen:
            continue
        seen.add(oid)
        for line in git('ls-tree', '-r', oid, '--', 'mathdot/research', 'mathdot/checks').decode('utf8', 'replace').splitlines():
            meta, path = line.split('\t', 1)
            hit = folder_key(path)
            if not hit:
                continue
            key, folder = hit
            s = studies.setdefault(key, dict(folder=folder, notes={}, files=set(), versions={}))
            s['files'].add(path)
            blob = meta.split()[2]
            if path.lower().endswith('.md'):
                s['notes'][path] = blob if not notmain or not s.get('main') else s['notes'].get(path, blob)
            if not notmain:
                s['main'] = True
                s['where'] = (name, oid, date)
            elif not s.get('main') and blob not in s['versions']:
                s['where'] = (name, oid, date)  # the branch that last brought something new
            s['versions'][blob] = 1
    for s in studies.values():
        order = sorted(s['notes'], key=lambda p: (p.count('/'), not p.endswith('README.md'), p))[:4]
        s['read'] = [s['notes'][p] for p in order]
        want.update(dict.fromkeys(s['read']))
    out, text, i = git('cat-file', '--batch', data='\n'.join(want).encode() + b'\n'), {}, 0
    while i < len(out):
        j = out.index(b'\n', i)
        head = out[i:j].split()
        i = j + 1
        if len(head) < 3:
            continue
        n = int(head[2])
        text[head[0].decode()] = out[i:i + n].decode('utf8', 'replace')
        i += n + 1
    for s in studies.values():
        s['text'] = [text[b] for b in s.pop('read') if b in text]
    return studies, len(refs)


def plain(t):
    t = re.sub(r'```.*?```|\$\$.*?\$\$', ' ', t, flags=re.S)
    t = re.sub(r'!?\[([^\]]*)\]\((?:[^()]|\([^()]*\))*\)', r'\1', t)
    t = re.sub(r'<?https?://\S+', '', t)
    t = re.sub(r'\b[0-9a-f]{12,64}\b', '#', t)
    return re.sub(r'[*`<>]', '', t)


def title(s, key):
    m = re.search(r'^#\s*(.+)', plain(s['text'][0]), re.M) if s['text'] else None
    t = m.group(1).strip() if m else ''
    if not t or PRIVATE.search(t):
        t = key.split('/')[-1].replace('-', ' ')
        t = t[0].upper() + t[1:]
    return t.replace('|', '/')[:140]


def quote(s, size=480):
    """The study's own words: how it works, then its results."""
    if not s['text']:
        return ''
    t = plain(s['text'][0])
    paras = [re.sub(r'\s+', ' ', p).strip() for p in re.split(r'\n\s*\n|\n(?=#|\s*[-|] )', t)]
    sents = []
    for p in paras:
        if p.startswith(('#', '|')) or p.count('|') > 3:
            continue
        for x in re.split(r'(?<=[.!?;])\s+(?=[A-Z(\d])', p.lstrip('- ')):
            if 40 < len(x) < 330 and not PRIVATE.search(x) and not DULL.search(x) and re.search(r'[a-z]{3}', x):
                sents.append(x)
    scored = []
    for i, x in enumerate(sents):
        v = 4 * (i == 0) + 2 * (i == 1)
        v += min(4, 2 * len(re.findall(r'\d(?:\.\d+)?\s?(?:%|x\b|×|ms|dB|MB|KB|bytes|/255)', x)))
        v += 2 * bool(re.search(r'(?i)\b(worth|recommend\w*|verdict|conclusion|loses|wins|no visible|fail\w*|lower|faster|slower|error)\b', x))
        v += bool(re.search(r'[=≤∫Σ√]', x))
        scored.append((-v, i, x))
    pick, n = [], 0
    for v, i, x in sorted(scored):
        if n + len(x) > size:
            continue
        pick.append((i, x))
        n += len(x)
        if len(pick) == 4:
            break
    return ' … '.join(x.replace('|', '/') for _, x in sorted(pick))


def sources(s):
    links = collections.OrderedDict()
    for t in s['text']:
        for m in re.finditer(r'https?://[^\s)\]>"\'|]+', t):
            u = m.group(0).rstrip('.,;:*`')
            if re.search(r'github\.com/(kasherdata|godotengine)|claude\.ai|chatgpt|localhost|raw\.githubusercontent\.com/kasherdata|dev\.epicgames|unrealengine|/EpicGames', u, re.I):
                continue
            a = re.search(r'arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})', u)
            d = re.search(r'doi\.org/(.+)', u)
            if a:
                links['https://arxiv.org/abs/' + a.group(1)] = 'arXiv ' + a.group(1)
            elif d:
                links[u] = 'doi ' + d.group(1)
            else:
                links[u] = re.sub(r'^https?://(www\.)?', '', u)[:60]
        for a in re.findall(r'(?i)arxiv[: ]+(\d{4}\.\d{4,5})', t):
            links.setdefault('https://arxiv.org/abs/' + a, 'arXiv ' + a)
    first = sorted(links.items(), key=lambda q: not q[1].startswith(('arXiv', 'doi')))[:4]
    return ', '.join('[%s](%s)' % (b, a) for a, b in first), len(links)


def words(t):
    stop = set('that with from this only when than into same more they their where have each which over also what were been does used uses using needs test tests exact paper known godot very most less light surface texture mathdot built branch'.split())
    return collections.Counter(w for w in re.findall(r'[a-z]{4,}', t.lower()) if w not in stop)


def relations(items):
    """For each study the closest ones, so that repeated work on one question is found together."""
    df = collections.Counter()
    vec = {}
    for k, t in items.items():
        vec[k] = words(t)
        df.update(vec[k].keys())
    n = len(items)
    index = collections.defaultdict(list)
    for k, v in vec.items():
        w = {a: (1 + math.log(c)) * math.log(n / df[a]) for a, c in v.items() if df[a] > 1}
        norm = math.sqrt(sum(x * x for x in w.values())) or 1
        vec[k] = {a: x / norm for a, x in w.items()}
        for a, x in vec[k].items():
            index[a].append((k, x))
    out = {}
    for k, v in vec.items():
        sc = collections.Counter()
        for a, x in v.items():
            for q, y in index[a]:
                if q != k:
                    sc[q] += x * y
        out[k] = [q for q, c in sc.most_common(3) if c > 0.3]
    return out


def anchor(key):
    return re.sub(r'[^a-z0-9]+', '-', key.lower()).strip('-')


def write(name, text):
    path = os.path.join(HERE, name)
    with open(path, 'w', encoding='utf8', newline='\n') as f:
        f.write(text.rstrip() + '\n')


def ledger_index():
    """Headings of the ledgers, for findings that have no folder of their own."""
    out = ['# What the ledgers say', '',
           'Some findings were only written into a ledger and have no folder. Each line links to its section. '
           'The ledgers stay the place for new entries. Back to [all research](../ALL_RESEARCH.md).', '']
    for path, name in (('mathdot/RESEARCH_LEDGER.md', 'Research ledger'), ('mathdot/BOSUN_MATHLAB_LEDGER.md', "Bosun's ledger"),
                       ('mathdot/research/FAILED_RESULTS.md', 'Failed results')):
        t = git('show', 'origin/%s:%s' % (MAIN, path)).decode('utf8', 'replace').splitlines()
        out += ['## ' + name, '']
        slugs = collections.Counter()
        for i, l in enumerate(t):
            m = re.match(r'(#+) (.+)', l)
            if not m:
                continue
            slug = re.sub(r'[^\w\- ]', '', plain(m.group(2)).strip().lower()).replace(' ', '-')  # as GitHub names headings
            slugs[slug] += 1
            slug += '-%d' % (slugs[slug] - 1) if slugs[slug] > 1 else ''
            if m.group(1) == '#' or PRIVATE.search(l):
                continue
            lead = next((plain(x).strip('- ') for x in t[i + 1:i + 8] if len(x) > 40 and not x.startswith(('#', '|', '```'))), '')
            lead = '' if PRIVATE.search(lead) else re.split(r'(?<=[.!?]) (?=[A-Z])', lead)[0][:260]
            out.append('%s- [%s](%s/blob/%s/%s#%s)%s' % ('  ' if len(m.group(1)) > 2 else '', plain(m.group(2)).replace('[', '(').replace(']', ')'), URL, MAIN, path, slug, ': ' + lead if lead else ''))
        out.append('')
    write('ledgers.md', '\n'.join(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--new', action='store_true', help='only list studies without an entry')
    a = ap.parse_args()
    entries = {}
    with open(os.path.join(HERE, 'entries.tsv'), encoding='utf8') as f:
        next(f)
        for n, line in enumerate(f, 2):
            p = line.rstrip('\n').split('|', 4)
            if len(p) != 5 or p[1] not in TOPICS or p[2] not in 'AG' or p[3] not in STATUS:
                sys.exit('entries.tsv line %d is malformed: %s' % (n, line[:120]))
            if p[0] in entries:
                sys.exit('entries.tsv has %s twice' % p[0])
            entries[p[0]] = p[1:]
    studies, nrefs = scan()
    new = sorted(k for k in studies if k not in entries and not READING.search(k))
    gone = sorted(k for k in entries if k not in studies)
    if a.new:
        for k in new:
            print('%s | %s | %s' % (k, title(studies[k], k), studies[k]['where'][0]))
        print('%d studies without an entry; %d entries whose folder is on no branch any more' % (len(new), len(gone)))
        return
    page = {}
    for k, e in entries.items():
        page[k] = TOPICS[e[0]][0]
    rel = relations({k: '%s %s %s' % (k.replace('-', ' '), e[3], e[3]) for k, e in entries.items() if e[0] != 'src'})
    for t, (name, head) in TOPICS.items():
        if t == 'src':
            continue
        ks = [k for k, e in entries.items() if e[0] == t]
        out = ['# ' + head, '', '%d studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.' % len(ks), '']
        for scope, sh in (('A', 'For any engine'), ('G', 'Only for Godot')):
            sel = [k for k in ks if entries[k][1] == scope]
            if not sel:
                continue
            out += ['## ' + sh, '']
            for st, (sn, _) in STATUS.items():
                part = sorted(k for k in sel if entries[k][2] == st)
                if not part:
                    continue
                out += ['### %s (%d)' % (sn, len(part)), '']
                for k in part:
                    s = studies.get(k)
                    out.append('<a id="%s"></a>' % anchor(k))
                    out.append('**%s.** %s  ' % ((title(s, k) if s else k).rstrip('.'), entries[k][3]))
                    if s:
                        q = quote(s)
                        if q:
                            out.append('*From its notes:* %s  ' % q)
                        src, n = sources(s)
                        if src:
                            out.append('*Sources:* %s%s  ' % (src, ' and %d more in the notes' % (n - 4) if n > 4 else ''))
                        near = rel.get(k)
                        if near:
                            out.append('*Related:* %s  ' % ', '.join('[%s](%s#%s)' % (q, '' if page[q] == name else page[q] + '.md', anchor(q)) for q in near))
                        b, oid, date = s['where']
                        out.append('*Where:* [`%s`](%s/tree/%s/%s), branch `%s`, commit %s, %s' % (s['folder'], URL, oid, s['folder'], b, oid[:10], date))
                    else:
                        out.append('*Where:* its folder is on no branch any more.')
                    out.append('')
        write(name + '.md', '\n'.join(out))
    # reading lists
    rd = sorted(k for k in studies if READING.search(k))
    out = ['# Reading lists of math sources', '',
           'Folders in which Dots read public math proofs and papers and noted what might carry over to graphics. Most of it led nowhere, '
           'and each list says so. Listed by their own titles, not judged one by one here. Back to [all research](../ALL_RESEARCH.md).', '',
           'Start with [the technique index](%s) if you look for a method.' % ('%s/tree/%s/%s' % (URL, studies['gln-technique-index']['where'][1], studies['gln-technique-index']['folder']) if 'gln-technique-index' in studies else URL), '']
    kinds = [('Public proof papers (Google formal papers)', r'public-proof|google|formal-papers'), ('GLn proof library', r'gln'),
             ('OpenAI proofs', r'openai'), ('Anthropic and joint lists', r'anthropic|alpoge|cross-lab'), ('Other collections', r'')]
    left = list(rd)
    for h, rx in kinds:
        part = [k for k in left if re.search(rx, k)]
        left = [k for k in left if k not in part]
        if part:
            out += ['## %s (%d)' % (h, len(part)), '']
            for k in part:
                s = studies[k]
                extra = entries[k][3].split(': ', 1)[-1] if k in entries else ''
                out.append('- [%s](%s/tree/%s/%s)%s, branch `%s`' % (title(s, k).replace('[', '(').replace(']', ')'), URL, s['where'][1], s['folder'], ': ' + extra.rstrip('.') if extra else '', s['where'][0]))
            out.append('')
    write('sources.md', '\n'.join(out))
    out = ['# New studies, not judged yet', '', 'Found by the script on some branch, without a line in entries.tsv. The text is the study\'s own. Back to [all research](../ALL_RESEARCH.md).', '']
    for k in new:
        s = studies[k]
        out += ['**%s.** %s  ' % (title(s, k).rstrip('.'), quote(s)), '*Where:* [`%s`](%s/tree/%s/%s), branch `%s`, commit %s, %s' % (s['folder'], URL, s['where'][1], s['folder'], s['where'][0], s['where'][1][:10], s['where'][2]), '']
    if not new:
        out.append('None at the moment.')
    write('new.md', '\n'.join(out))
    ledger_index()
    # main page
    judged = [k for k, e in entries.items() if e[0] != 'src']
    rows = ['| Topic | Studies | ' + ' | '.join(v[0] for v in STATUS.values()) + ' |', '|---|--:|' + '--:|' * len(STATUS)]
    for t, (name, head) in TOPICS.items():
        if t == 'src':
            continue
        c = collections.Counter(entries[k][2] for k in judged if entries[k][0] == t)
        rows.append('| [%s](all-research/%s.md) | %d | %s |' % (head, name, sum(c.values()), ' | '.join(str(c[s] or '') for s in STATUS)))
    c = collections.Counter(entries[k][2] for k in judged)
    rows.append('| **All** | **%d** | %s |' % (len(judged), ' | '.join('**%d**' % c[s] for s in STATUS)))
    index = []
    for t, (name, head) in TOPICS.items():
        ks = sorted(k for k in judged if entries[k][0] == t)
        if ks:
            index += ['<details><summary>%s (%d)</summary>' % (head, len(ks)), '', ', '.join('[%s](all-research/%s.md#%s)' % (k, name, anchor(k)) for k in ks), '', '</details>', '']
    with open(os.path.join(HERE, 'overview.md'), encoding='utf8') as f:
        t = f.read()
    def lead(m):
        k = m.group(1)
        if k not in entries:
            sys.exit('overview.md names an unknown study: ' + k)
        return '[%s](all-research/%s.md#%s)' % (k, page[k], anchor(k))
    t = re.sub(r'\{\{([^{}]+)\}\}', lead, t)
    for a_, b_ in (('@TABLE@', '\n'.join(rows)), ('@INDEX@', '\n'.join(index)), ('@STUDIES@', str(len(judged))), ('@READING@', str(len(rd))),
                   ('@BRANCHES@', '{:,}'.format(nrefs)), ('@NEW@', str(len(new))), ('@STATUS@', '\n'.join('- **%s:** %s.' % v for v in STATUS.values()))):
        t = t.replace(a_, b_)
    write(os.path.join('..', 'ALL_RESEARCH.md'), t)
    print('%d judged, %d reading lists, %d new, %d branches; %d entries without a folder %s' % (len(judged), len(rd), len(new), nrefs, len(gone), gone[:5]))


if __name__ == '__main__':
    main()
