set -eu
if [ -e /root/screenshot-lab/gui-views-workflow.json ]; then
    python3 /root/screenshot-lab/gui-views-workflow.py cleanup
fi
