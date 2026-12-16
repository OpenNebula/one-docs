set -eu
if [ -e /root/screenshot-lab/vm-operations-workflow.json ]; then
    python3 -u /root/screenshot-lab/vm-operations.py cleanup
fi
