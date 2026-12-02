"""Turn the daily key checks (keys-health.yml) into one GitHub issue.

Any key failing: open the issue "A posting key stopped working", or add
today's result to it if it is already open. GitHub emails the repository's
owner about a new issue. Every key working: close that issue. Exits 1 when
a key failed, so the run itself shows red too.

Reads the steps' outcomes from YOUTUBE, INSTAGRAM, FACEBOOK and their
one-line results from report/<name>.txt. Nothing here can hold a key: the
checks never print one.
"""
import json
import os
import pathlib
import subprocess
import sys

TITLE = 'A posting key stopped working'
SERVICES = [
    ('youtube', 'YouTube', 'docs/YOUTUBE-SETUP.md'),
    ('instagram', 'Instagram', 'docs/INSTAGRAM-SETUP.md'),
    ('facebook', 'Facebook Page', 'docs/FACEBOOK-SETUP.md'),
]


def said(name):
    try:
        lines = [l.strip() for l in pathlib.Path('report', f'{name}.txt').read_text().splitlines() if l.strip()]
    except OSError:
        lines = []
    return (lines[-1] if lines else 'no result')[:800]


def gh(*args):
    return subprocess.run(['gh', *args, '--repo', os.environ['REPO']], check=True, capture_output=True,
                          text=True).stdout


def main():
    rows, bad = [], []
    for key, label, guide in SERVICES:
        outcome = os.environ.get(key.upper(), '')
        text = said(key)
        if text == 'not set up':
            rows.append(f'- **{label}:** not set up, skipped')
        elif outcome == 'success':
            rows.append(f'- **{label}:** works')
        else:
            bad.append(label)
            rows.append(f'- **{label}: NOT WORKING.** {text}\n  What to do: {guide} (its "Later" part), then run '
                        f'"Check the {label.split()[0]} key".')
    run = os.environ.get('RUN_URL', '')
    body = '\n'.join(rows) + f'\n\nChecked by {run}'
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a') as f:
            f.write('## Posting keys\n\n' + body + '\n')
    print(body)

    found = json.loads(gh('issue', 'list', '--state', 'open', '--search', f'"{TITLE}" in:title',
                          '--json', 'number,title') or '[]')
    issue = next((i['number'] for i in found if i['title'] == TITLE), None)
    if bad:
        text = ('Films will not reach ' + ', '.join(bad) + ' until this is fixed. Nothing was posted by this check.\n\n'
                + body)
        if issue:
            gh('issue', 'comment', str(issue), '--body', text)
        else:
            gh('issue', 'create', '--title', TITLE, '--body', text)
        return 1
    if issue:
        gh('issue', 'comment', str(issue), '--body', 'Every posting key works again.\n\n' + body)
        gh('issue', 'close', str(issue))
    return 0


if __name__ == '__main__':
    sys.exit(main())
