set -eu
python3 - <<'PY'
import json
import os
from pathlib import Path
import subprocess

name = 'oneslurm-service'
marker = Path('/root/screenshot-lab/oneslurm-workflow.json')
# The browser imports the service. Replace the old marker with this baseline.
output = subprocess.check_output(['su', '-', 'oneadmin', '-c', 'oneflow-template list -j'], text=True)
templates = json.loads(output)['DOCUMENT_POOL'].get('DOCUMENT') or []
if isinstance(templates, dict):
    templates = [templates]
marker.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
with marker.open('w') as stream:
    json.dump({'name': name, 'workflow_id': os.environ['SUNSTONE_WORKFLOW_ID'],
               'previous_ids': [str(t['ID']) for t in templates]}, stream)
marker.chmod(0o600)
print('OneSlurm workflow prepared; the browser will import the service template.')
PY
