#!/usr/bin/env bash
# Run from this machine (not on the Pi). Syncs the weatherbridge source and
# systemd unit files to the Pi, then runs setup-pi.sh there over SSH.
#
# Usage: provisioning/deploy.sh <pi-user@pi-host>
set -euo pipefail

if [[ $# -ne 1 ]]; then
    echo "Usage: $0 <pi-user@pi-host>" >&2
    exit 1
fi

PI_TARGET="$1"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "Sending bridge/ and systemd/ to ${PI_TARGET}:/tmp/weatherbridge-deploy ..."
# Uses tar-over-ssh rather than rsync, since a freshly flashed Pi image may
# not have rsync installed yet (setup-pi.sh installs it for later use).
ssh "${PI_TARGET}" 'rm -rf /tmp/weatherbridge-deploy && mkdir -p /tmp/weatherbridge-deploy'
tar -C "${REPO_ROOT}" \
    --exclude="bridge/.venv" \
    --exclude="__pycache__" \
    --exclude="*.egg-info" \
    --exclude=".pytest_cache" \
    --exclude=".mypy_cache" \
    --exclude=".ruff_cache" \
    -czf - bridge systemd \
    | ssh "${PI_TARGET}" 'tar -xzf - -C /tmp/weatherbridge-deploy'

echo "Syncing setup script to ${PI_TARGET}:/tmp/setup-pi.sh ..."
scp "${REPO_ROOT}/provisioning/setup-pi.sh" "${PI_TARGET}:/tmp/setup-pi.sh"

echo "Running remote setup (you will be prompted for the sudo password on the Pi) ..."
ssh -t "${PI_TARGET}" "chmod +x /tmp/setup-pi.sh && sudo /tmp/setup-pi.sh"

echo "Done. SSH in and edit /etc/default/weatherbridge to set PWS_API_KEY, then:"
echo "  sudo systemctl restart weatherbridge rtldavis"
