"""Builds the web page, lists and CSV files from docs/data.json."""
import csv, datetime, glob, json, os, re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HELP = {
    'Role intake and job ads': 'Agree what the job is and write the ad',
    'Sourcing and talent mapping': 'Work out where people are and find them',
    'Screening and shortlisting': 'Compare applications with the criteria',
    'Outreach and candidate messages': 'Write to candidates and keep them informed',
    'Interviews and assessment': 'Build interviews, score them and debrief',
    'Offers, pay and onboarding': 'Benchmark pay, make offers, plan the first months',
    'Employer brand and marketing': 'Careers pages, LinkedIn and recruitment marketing',
    'Recruiting analytics and reporting': 'Funnels, dashboards and reports',
    'Agency and client work': 'Win clients and manage placements',
    'Compliance and AI rules': 'Fairness, privacy and employment rules',
    'Wider HR and people': 'HR work beyond hiring',
    'Setup and helpers': 'Set up a skill pack and find your way around',
}
SKILL_COLS = [('name', 'Skill'), ('desc', 'What it does'), ('stage', 'Recruiting stage'), ('task', 'Task'), ('works', 'Works with'),
              ('author', 'Author'), ('user', 'GitHub username'), ('repo', 'Project'), ('licence', 'Licence'), ('url', 'Link')]
PROJECT_COLS = [('name', 'Project'), ('desc', 'What it does'), ('type', 'Type'), ('author', 'Author'), ('user', 'GitHub username'),
                ('stars', 'Stars'), ('licence', 'Licence'), ('updated', 'Last updated'), ('url', 'Link')]


def slug(s): return re.sub(r'[^a-z]+', '-', s.lower()).strip('-')
def md(s): return re.sub(r'[<>\n\r]', ' ', str(s)).replace('|', '/').replace('[', '(').replace(']', ')')
def link(u): return u.replace(' ', '%20').replace('(', '%28').replace(')', '%29')
def user_link(x): return f"[{md(x['author'])}](https://github.com/{x['user']})"


def write_csv(name, rows, cols):
    for folder in ('data', 'docs'):
        with open(ROOT / folder / name, 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow([label for _, label in cols])
            for x in rows:
                # A leading apostrophe stops spreadsheets running text as a formula.
                w.writerow([("'" + str(x[k]) if str(x[k])[:1] in ('=', '+', '-', '@') else x[k]) for k, _ in cols])


def build():
    data = json.loads((ROOT / 'docs/data.json').read_text())
    skills, projects, stages = data['skills'], data['projects'], data['stages']
    write_csv('skills.csv', skills, SKILL_COLS)
    write_csv('projects.csv', projects, PROJECT_COLS)

    for f in glob.glob(str(ROOT / 'browse/*.md')):
        os.remove(f)
    note = '[Back to the map](../README.md) · [Use at your own risk](../DISCLAIMER.md)'
    for stage in stages:
        rows = [x for x in skills if x['stage'] == stage]
        out = f'# {stage}\n\n{len(rows)} skills. {note}\n'
        for task in dict.fromkeys(x['task'] for x in rows):
            group = [x for x in rows if x['task'] == task]
            out += f'\n## {task} ({len(group)})\n\n| Skill | What it does | Author | Works with | Licence |\n|---|---|---|---|---|\n'
            out += ''.join(f"| [{md(x['name'])}]({link(x['url'])}) | {md(x['desc'])} | {user_link(x)} | {x['works']} | {x['licence']} |\n" for x in group)
        (ROOT / f'browse/{slug(stage)}.md').write_text(out)
    types = Counter(x['type'] for x in projects)
    out = f'# Projects by type\n\n{note}\n'
    for t, n in types.most_common():
        out += f'\n## {t} ({n})\n\n| Project | What it does | Author | Stars | Licence |\n|---|---|---|---|---|\n'
        out += ''.join(f"| [{md(x['name'])}]({x['url']}) | {md(x['desc'])} | {user_link(x)} | {x['stars']} | {x['licence']} |\n" for x in projects if x['type'] == t)
    (ROOT / 'browse/projects.md').write_text(out)

    names = {x['user']: x for x in projects + skills}
    users = sorted(names, key=str.lower)
    (ROOT / 'CREDITS.md').write_text(
        f'# Credits\n\nThis map exists because {len(users)} people and organisations shared their work. Thank you.\n\n'
        'Every project belongs to its author. If you find something useful here, star the original.\n\n'
        + ' · '.join(user_link(names[u]) for u in users) + '\n')

    count = Counter(x['stage'] for x in skills)
    day = datetime.date.fromisoformat(data['checked'])
    values = {
        'SKILLS': f'{len(skills):,}', 'PROJECTS': f'{len(projects):,}', 'AUTHORS': f'{len(users):,}',
        'CHECKED': f'{day.day} {day:%B %Y}',
        'STAGE_ROWS': '\n'.join(f'| [{s}](browse/{slug(s)}.md) | {HELP.get(s, "")} | {count[s]} |' for s in stages),
        'TYPES': ' · '.join(f'{t} ({n})' for t, n in types.most_common() if t != 'AI skill collection'),
    }
    for src, dst in (('templates/README.md', 'README.md'), ('templates/index.html', 'docs/index.html')):
        text = (ROOT / src).read_text()
        for k, v in values.items():
            text = text.replace('{{' + k + '}}', v)
        (ROOT / dst).write_text(text)
    print({k: v for k, v in values.items() if k not in ('STAGE_ROWS', 'TYPES')})


if __name__ == '__main__':
    build()
