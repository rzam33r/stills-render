"""The daily key check turns failures into one GitHub issue, and closes it when fixed.

    python3 tests/test_keys_alarm.py

With a pretend "gh" on PATH that records what it is asked to do:
- a failing key opens "A posting key stopped working", naming the service,
  its own reason and the setup guide; the run fails;
- a second failing day adds a comment to the open issue, never a second issue;
- every key working closes the open issue; with none open, nothing is touched;
- a key that is not set up is skipped, not reported as broken.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
bad = 0


def say(ok, msg):
    global bad
    bad += not ok
    print(('ok   ' if ok else 'FAIL ') + msg)


work = pathlib.Path(tempfile.mkdtemp())
bin_dir = work / 'bin'
bin_dir.mkdir()
calls = work / 'calls.jsonl'
open_issues = work / 'open.json'
(bin_dir / 'gh').write_text(f'''#!/usr/bin/env python3
import json, sys
args = sys.argv[1:]
with open({str(calls)!r}, 'a') as f:
    f.write(json.dumps(args) + '\\n')
if args[:2] == ['issue', 'list']:
    print(open({str(open_issues)!r}).read())
''')
(bin_dir / 'gh').chmod(0o755)


def day(outcomes, texts, issues):
    open_issues.write_text(json.dumps(issues))
    calls.write_text('')
    report = work / 'report'
    report.mkdir(exist_ok=True)
    for name, text in texts.items():
        (report / f'{name}.txt').write_text(text + '\n')
    env = dict(os.environ, PATH=f'{bin_dir}:{os.environ["PATH"]}', REPO='rzam33r/stills-render',
               RUN_URL='https://github.com/rzam33r/stills-render/actions/runs/1')
    env.pop('GITHUB_STEP_SUMMARY', None)
    env.update({k.upper(): v for k, v in outcomes.items()})
    r = subprocess.run([sys.executable, str(ROOT / 'tools' / 'keys_alarm.py')], cwd=work, env=env,
                       capture_output=True, text=True)
    done = [json.loads(l) for l in calls.read_text().splitlines() if l.strip()]
    return r.returncode, [c for c in done if c[:2] != ['issue', 'list']]


blocked = ('FAILED: Signing in to Instagram: Meta has blocked this app\'s API access ("API access blocked"). '
           'A new key will not help.')
code, done = day({'youtube': 'success', 'instagram': 'failure', 'facebook': 'success'},
                 {'youtube': 'The YouTube key works', 'instagram': blocked, 'facebook': 'works'}, [])
create = [c for c in done if c[:2] == ['issue', 'create']]
body = create[0][create[0].index('--body') + 1] if create else ''
say(code == 1 and len(create) == 1 and 'A posting key stopped working' in create[0]
    and 'Instagram: NOT WORKING' in body and 'API access blocked' in body and 'docs/INSTAGRAM-SETUP.md' in body
    and 'YouTube:** works' in body and 'Films will not reach Instagram' in body,
    'a failing key opens one issue with the service, its reason and the guide; the run fails')

code, done = day({'youtube': 'success', 'instagram': 'failure', 'facebook': 'failure'},
                 {'youtube': 'works', 'instagram': blocked, 'facebook': 'FAILED: blocked too'},
                 [{'number': 7, 'title': 'A posting key stopped working'}])
say(code == 1 and [c[:3] for c in done] == [['issue', 'comment', '7']],
    'the next failing day comments on the open issue instead of opening another')

code, done = day({'youtube': 'success', 'instagram': 'success', 'facebook': 'success'},
                 {'youtube': 'works', 'instagram': 'works', 'facebook': 'works'},
                 [{'number': 7, 'title': 'A posting key stopped working'}])
say(code == 0 and [c[:3] for c in done] == [['issue', 'comment', '7'], ['issue', 'close', '7']],
    'when every key works again, the issue is told so and closed')

code, done = day({'youtube': 'success', 'instagram': 'success', 'facebook': 'success'},
                 {'youtube': 'works', 'instagram': 'works', 'facebook': 'not set up'}, [])
say(code == 0 and done == [], 'all working and no issue open: nothing is touched; a key not set up is skipped')

print('\nall good' if not bad else f'\n{bad} failing')
sys.exit(1 if bad else 0)
