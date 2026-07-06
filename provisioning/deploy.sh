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
# Runs setup-pi.sh detached (setsid + nohup, output to a log file) so that a
# dropped SSH/WiFi connection during slow steps (apt-get, go build) does not
# kill the provisioning script partway through.
echo "Starting remote setup in the background ..."
ssh "${PI_TARGET}" '
    chmod +x /tmp/setup-pi.sh
    rm -f /tmp/setup-pi.log /tmp/setup-pi.exit
    sudo -n setsid nohup bash -c "/tmp/setup-pi.sh > /tmp/setup-pi.log 2>&1; echo \$? > /tmp/setup-pi.exit" < /dev/null > /dev/null 2>&1 &
'

echo "Waiting for remote setup to finish ..."
while true; do
    if ssh "${PI_TARGET}" 'test -f /tmp/setup-pi.exit' 2>/dev/null; then
        break
    fi
    ssh "${PI_TARGET}" 'tail -n 20 /tmp/setup-pi.log 2>/dev/null || true' || true
    sleep 10
done

EXIT_CODE="$(ssh "${PI_TARGET}" 'cat /tmp/setup-pi.exit')"
ssh "${PI_TARGET}" 'tail -n 60 /tmp/setup-pi.log'

if [[ "${EXIT_CODE}" -ne 0 ]]; then
    echo "Remote setup failed with exit code ${EXIT_CODE}. Full log: /tmp/setup-pi.log on the Pi." >&2
    exit "${EXIT_CODE}"
fi

echo "Done. SSH in and edit /etc/default/weatherbridge to set PWS_API_KEY, then:"
echo "  sudo systemctl restart weatherbridge rtldavis"
