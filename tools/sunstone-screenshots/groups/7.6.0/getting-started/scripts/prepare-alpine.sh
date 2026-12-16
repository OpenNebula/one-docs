# Track Alpine VMs instantiated by the getting-started browser workflows.
set -eu
python3 - <<'PY'
import json
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

def one(command):
    return ET.fromstring(subprocess.check_output(['su', '-', 'oneadmin', '-c', command], text=True))

name = 'alpine'
marker = Path('/root/screenshot-lab/alpine-workflow.json')
# The browser instantiates this VM. Record a fresh baseline for its teardown.
vms = one('onevm list -x').findall('VM')
templates = [t for t in one('onetemplate list -x').findall('VMTEMPLATE')
             if (t.findtext('NAME') or '').lower().startswith('alpine')]
if not templates:
    raise SystemExit('Expected a preinstalled Alpine template in this lab.')
# Prefer the original template when previous attempts left additional clones.
templates.sort(key=lambda t: int(t.findtext('ID')))
marker.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
with marker.open('w') as stream:
    json.dump({'name': name, 'workflow_id': os.environ['SUNSTONE_WORKFLOW_ID'],
               'template_id': templates[0].findtext('ID'),
               'previous_ids': [v.findtext('ID') for v in vms]}, stream)
marker.chmod(0o600)
print('Alpine workflow prepared; no VM has been created yet.')
PY
