set -eu
if [ -e /root/screenshot-lab/hosts-clusters-workflow.json ]; then
    python3 -u /root/screenshot-lab/hosts-clusters.py cleanup
fi
