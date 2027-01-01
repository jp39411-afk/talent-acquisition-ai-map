"""Weekly refresh of docs/data.json.

1. Refreshes stars, dates and licences, and removes projects deleted from GitHub.
2. Looks for added or removed skills in projects that changed.
3. Searches GitHub for new recruiting skill projects.

Files from other projects are only ever read as text. Nothing is run.
"""
import datetime, hashlib, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

from build import ROOT, build
from taxonomy import STAGES, T, classify, relevant, tidy, title

TOKEN = os.environ['GITHUB_TOKEN']
TODAY = datetime.date.today()
MAX_NEW_PROJECTS = 25          # per run
MAX_SKILLS_PER_PROJECT = 40    # per run, so one project cannot flood the table
TOPICS = ['recruiting', 'recruiter', 'recruitment', 'hiring', '"talent acquisition"', 'sourcing candidates', 'interview hiring']
KINDS = ['claude skills', 'claude code', 'codex skills', 'agent skills', 'claude plugin']
RECRUITING = re.compile(r'recruit|talent|hiring|staffing|headhunt|sourc(e|er|ing) candidates|interviewer|\bHR\b|human resources', re.I)
NOT_RECRUITER = re.compile(r'job.?(search|seek|hunt|applica)|career.?ops|your (resume|cv)|tailor|cover letter|interview prep|get hired|land (a|your)|apply (to|for)|auto.?apply|leetcode|for (job|candidates)|portfolio|homework|assignment'
                           r'|job.?ready|remote.?job|negotiat\w* (your|sparring)|salary negotiation|hired.in|international students|autopilot|jobs? (already )?applied|job listing|jobs? scraper|profile.review|career coach|ugc|creators', re.I)
IN_SKILL = re.compile(r'recruit|talent|hiring|\bhire|candidate|interview|headhunt|resume|\bcv\b|job (desc|post|ad|spec)|boolean|applicant|scorecard|onboard|\bhr\b|human resource|headcount|employer brand|workforce|staffing|offer letter|vacanc', re.I)
NON_LATIN = re.compile(r'[\u0370-\u1fff\u2e80-\ud7ff\uf900-\ufaff]')
FOREIGN = re.compile(r'\b(una?|los|las|del|que|con|para|der|die|und|dos|uma|por|est|les|des|pour|avec|untuk|yang|dengan|voor|een)\b', re.I)


def get(url, api=True, body=None):
    headers = {'User-Agent': 'recruiting-skills-map'}
    if api:
        headers |= {'Authorization': f'Bearer {TOKEN}', 'Accept': 'application/vnd.github+json'}
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=headers, data=json.dumps(body).encode() if body else None)
            with urllib.request.urlopen(req, timeout=30) as r:
                text = r.read(40_000_000 if api else 1_000_000).decode('utf-8', 'replace')
            return json.loads(text) if api else text
        except urllib.error.HTTPError as e:
            if e.code in (404, 409, 451):
                return None
            if attempt == 2:
                raise
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            if attempt == 2:
                raise
        time.sleep(20 * (attempt + 1))


def raw(repo, path):
    return get(f'https://raw.githubusercontent.com/{repo}/HEAD/{urllib.parse.quote(path)}', api=False) or ''


def key(*parts): return hashlib.sha1('/'.join(parts).lower().encode()).hexdigest()[:12]


def clean(s, limit=400):
    s = re.sub(r'https?://\S+|[\w.+-]+@[\w-]+\.[\w.]+|\+?\d[\d ()-]{8,}\d', '', s or '')
    s = re.sub(r'\s+', ' ', re.sub(r'[*_`#|<>]+', ' ', s)).strip(' -—"\'')
    return s if len(s) <= limit else s[:limit].rsplit(' ', 1)[0] + '…'


def front_matter(text):
    m = re.match(r'\ufeff?---\s*\n(.*?)\n---', text, re.S)
    if not m:
        return '', ''
    def field(k):
        f = re.search(rf'^{k}:[ \t]*(?:[>|][+-]?[ \t]*\n)?(.*(?:\n[ \t]+.*)*)', m[1], re.M)
        return re.sub(r'\s+', ' ', f[1]).strip(' "\'') if f else ''
    return field('name'), field('description')


def author_name(repo):
    def tidy_name(a):
        a = re.sub(r'\s*(<[^>]*>|\([^)]*\)|https?://\S+|\S+@\S+|All rights reserved\.?|(,|and) (the )?[\w -]*contributors\.?)', '', a, flags=re.I).strip(' .,')
        return a if 1 < len(a) <= 48 and not re.search(r'your name|\[|\{|free software|apache|contributors$|author|licen|claude', a, re.I) else ''
    try:
        a = json.loads(raw(repo, '.claude-plugin/plugin.json') or '{}').get('author')
        a = tidy_name(a.get('name', '') if isinstance(a, dict) else a or '')
        if a:
            return a
    except (ValueError, AttributeError):
        pass
    m = re.search(r'copyright\s*(?:\(c\)|©)?\s*20\d\d(?:\s*[-–]\s*20\d\d)?,?\s*([^\n]+)', raw(repo, 'LICENSE')[:1500], re.I)
    return (tidy_name(m[1]) if m else '') or repo.split('/')[0]


def repo_details(repos):
    """Returns {repo: details}. A value of None means GitHub says the project is gone."""
    found = {}
    for i in range(0, len(repos), 50):
        part = repos[i:i + 50]
        q = ' '.join(f'r{j}: repository(owner: {json.dumps(r.split("/")[0])}, name: {json.dumps(r.split("/")[1])}) '
                     '{ stargazerCount pushedAt licenseInfo { spdxId } }' for j, r in enumerate(part))
        res = get('https://api.github.com/graphql', body={'query': '{' + q + '}'})
        gone = {e['path'][0] for e in res.get('errors', []) if e.get('type') == 'NOT_FOUND' and e.get('path')}
        for j, r in enumerate(part):
            node = (res.get('data') or {}).get(f'r{j}')
            if node:
                found[r] = node
            elif f'r{j}' in gone:
                found[r] = None
    return found


def main():
    path = ROOT / 'docs/data.json'
    data = json.loads(path.read_text())
    skills, projects = data['skills'], {x['repo']: x for x in data['projects']}
    seen_file = ROOT / 'data/seen.txt'
    seen = set(seen_file.read_text().split())
    blocked = {l.split('#')[0].strip().lower() for l in (ROOT / 'data/exclude.txt').read_text().splitlines()} - {''}
    is_blocked = lambda repo: repo.lower() in blocked or repo.split('/')[0].lower() in blocked
    before = len(skills)

    # 1. Refresh what is already listed.
    details = repo_details(list(projects))
    if len(details) < len(projects) * 0.9:
        sys.exit('GitHub answered for too few projects. Nothing was changed.')
    changed, removed = [], []
    was = {r: p['updated'] for r, p in projects.items()}
    for repo, d in details.items():
        p = projects[repo]
        if d is None:
            removed.append(repo)
            continue
        if (d['pushedAt'] or '')[:10] > p['updated'] and p['type'] == 'AI skill collection':
            changed.append(repo)
        p['stars'] = d['stargazerCount']
        p['updated'] = (d['pushedAt'] or p['updated'])[:10]
        spdx = (d['licenseInfo'] or {}).get('spdxId')
        if spdx and spdx != 'NOASSERTION':
            p['licence'] = spdx
    for repo in list(projects):
        if repo in removed or is_blocked(repo):
            del projects[repo]

    # 2. Find new projects.
    new = {}
    since = TODAY - datetime.timedelta(days=21)
    for topic in TOPICS:
        for kind in KINDS:
            q = urllib.parse.urlencode({'q': f'{topic} {kind} pushed:>={since}', 'sort': 'updated', 'per_page': 50})
            for x in (get(f'https://api.github.com/search/repositories?{q}') or {}).get('items', []):
                n, about = x['full_name'], f"{x['name'].replace('-', ' ')} {x['description'] or ''}"
                if (n not in projects and key(n) not in seen and not x['fork'] and not is_blocked(n)
                        and RECRUITING.search(about) and not NOT_RECRUITER.search(about)):
                    new[n] = x
            time.sleep(2.2)
    print(f'{len(changed)} changed, {len(removed)} removed, {len(new)} possible new projects')

    # 3. Read the skill files of changed and new projects.
    same = {(x['name'].lower(), x['desc'][:60].lower()) for x in skills}
    added = 0
    for repo in changed + sorted(new, key=lambda n: -new[n]['stargazers_count'])[:MAX_NEW_PROJECTS]:
        try:
            tree = get(f'https://api.github.com/repos/{repo}/git/trees/HEAD?recursive=1')
        except (OSError, ValueError) as e:  # one bad project must not stop the update
            print(f'Skipped {repo}: {type(e).__name__}')
            if repo in projects:
                projects[repo]['updated'] = was[repo]  # so it is tried again next week
            continue
        if not tree:
            continue
        files = {t['path'] for t in tree['tree'] if t['type'] == 'blob' and t.get('mode') != '120000'}
        paths = sorted(f for f in files if f.split('/')[-1] == 'SKILL.md')
        if not tree.get('truncated'):
            skills = [x for x in skills if x['repo'] != repo or urllib.parse.unquote(x['url'].split('/blob/HEAD/')[1]) in files]
        fresh = [p for p in paths if key(repo, p) not in seen]
        codex = any(f.startswith('.codex') or f.split('/')[-1] == 'AGENTS.md' or '.agents/' in f for f in files)
        who = None
        for p in fresh[:MAX_SKILLS_PER_PROJECT]:
            seen.add(key(repo, p))
            name, desc = front_matter(raw(repo, p))
            name = clean(name or p.split('/')[-2] if '/' in p else name, 80)
            desc = tidy(clean(desc))
            if not name or len(desc) < 25 or len(NON_LATIN.findall(desc)) > 8 or len(FOREIGN.findall(desc)) >= 3:
                continue
            if NOT_RECRUITER.search(f'{name} {desc}'):
                continue
            if not relevant(name, desc) or (len(paths) > 25 and not IN_SKILL.search(f'{name.replace("-", " ")} {desc}')):
                continue
            shown = title(name)
            if (shown.lower(), desc[:60].lower()) in same:
                continue
            same.add((shown.lower(), desc[:60].lower()))
            who = who or (projects[repo]['author'] if repo in projects else author_name(repo))
            stage, task = classify(name, desc)
            skills.append(dict(name=shown, desc=desc, stage=stage, task=task, works='Claude + Codex' if codex else 'Claude', author=who,
                               user=repo.split('/')[0], repo=repo, licence='', pick=False,
                               url=f'https://github.com/{repo}/blob/HEAD/{urllib.parse.quote(p)}'))
            added += 1
        if repo in new:
            seen.add(key(repo))
            if who:
                x = new[repo]
                spdx = (x['license'] or {}).get('spdx_id')
                about = clean(x['description'], 210)
                if len(about) < 25 or len(NON_LATIN.findall(about)) > 8:
                    about = 'A collection of recruiting skills for AI assistants'
                projects[repo] = dict(repo=repo, author=who, desc=about, type='AI skill collection', works='Claude + Codex' if codex else 'Claude',
                                      stars=x['stargazers_count'], updated=x['pushed_at'][:10], pick=False, url=x['html_url'], user=repo.split('/')[0],
                                      licence=spdx if spdx and spdx != 'NOASSERTION' else 'See repo' if spdx else 'Not stated', name=repo.split('/')[1])

    # 4. Tidy, check and save.
    skills = [x for x in skills if x['repo'] in projects]
    count = {}
    for x in skills:
        x['licence'] = projects[x['repo']]['licence']
        count[x['repo']] = count.get(x['repo'], 0) + 1
    projects = {r: p for r, p in projects.items() if p['type'] != 'AI skill collection' or r in count}
    for r, p in projects.items():
        p['skills'] = count.get(r, 0)
    if len(skills) < before * 0.85:
        sys.exit(f'Skills would fall from {before} to {len(skills)}. That looks wrong, so nothing was changed.')
    order = {}
    for a, b, _ in T:
        order.setdefault((a, b), len(order))
    skills.sort(key=lambda x: (STAGES.index(x['stage']), order.get((x['stage'], x['task']), 999), not x['pick']))  # stable: keeps the order within a task
    listed = sorted(projects.values(), key=lambda x: (x['type'] != 'AI skill collection', not x['pick'], -x['stars'], x['repo'].lower()))
    path.write_text(json.dumps(dict(checked=str(TODAY), stages=STAGES, skills=skills, projects=listed), ensure_ascii=False, separators=(',', ':')))
    seen_file.write_text('\n'.join(sorted(seen)) + '\n')
    print(f'{added} skills added. {before} skills before, {len(skills)} now.')
    build()


if __name__ == '__main__':
    main()
