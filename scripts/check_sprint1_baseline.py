"""Check that the original Sprint I report and its Git tag remain intact."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
record = json.loads((ROOT/'docs/sprint2/BASELINE.json').read_text())
commit = subprocess.check_output(['git','rev-parse','sprint1-final^{}'],cwd=ROOT,text=True).strip()
assert commit == record['commit'], 'The preserved Sprint I tag changed'
original = subprocess.check_output(['git','show','sprint1-final:'+record['report_path']],cwd=ROOT)
current = (ROOT/record['report_path']).read_bytes()
assert current == original, 'Do not modify the original Sprint I report'
assert hashlib.sha256(current).hexdigest() == record['report_sha256']
print('Sprint I baseline verified:',commit)
print('Original report is unchanged.')
