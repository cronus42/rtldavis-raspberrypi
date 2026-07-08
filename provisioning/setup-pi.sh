#!/usr/bin/env bash
# Runs ON the Raspberry Pi as root (invoked via deploy.sh over SSH, or copy
# this repo to the Pi and run it directly with sudo).
#
# Expects /tmp/weatherbridge-deploy/bridge and /tmp/weatherbridge-deploy/systemd
# to already be present, as populated by provisioning/deploy.sh.
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
    echo "This script must be run as root (sudo)." >&2
    exit 1
fi

RTLDAVIS_REPO="https://github.com/nathanmsmith/rtldavis"
RTLDAVIS_DIR="/opt/rtldavis"
BRIDGE_DIR="/opt/weatherbridge"
DEPLOY_ROOT="/tmp/weatherbridge-deploy"
BRIDGE_SRC="${DEPLOY_ROOT}/bridge"
SYSTEMD_SRC="${DEPLOY_ROOT}/systemd"

echo "==> Installing system packages"
apt-get update
apt-get install -y \
    golang-go \
    git \
    rsync \
    librtlsdr-dev \
    rtl-sdr \
    i2c-tools \
    python3-venv \
    python3-full

echo "==> Blacklisting the DVB kernel driver that conflicts with rtl-sdr userspace access"
cat > /etc/modprobe.d/blacklist-rtl2832.conf <<'EOF'
blacklist dvb_usb_rtl28xxu
blacklist rtl2832
blacklist rtl2830
EOF

echo "==> Enabling I2C kernel module for this boot (persisted via boot config.txt already)"
modprobe i2c-dev || true

echo "==> Creating weatherbridge system user"
if ! id weatherbridge >/dev/null 2>&1; then
    useradd --system --home-dir "${BRIDGE_DIR}" --shell /usr/sbin/nologin weatherbridge
fi
if ! getent group i2c >/dev/null; then
    groupadd i2c
fi
usermod -aG i2c weatherbridge

echo "==> Fetching/building rtldavis"
if [[ ! -d "${RTLDAVIS_DIR}/.git" ]]; then
    git clone "${RTLDAVIS_REPO}" "${RTLDAVIS_DIR}"
else
    git -C "${RTLDAVIS_DIR}" pull --ff-only
fi
(cd "${RTLDAVIS_DIR}" && go build -o rtldavis .)

echo "==> Installing weatherbridge Python package"
mkdir -p "${BRIDGE_DIR}"
rsync -a --delete "${BRIDGE_SRC}/" "${BRIDGE_DIR}/"
python3 -m venv "${BRIDGE_DIR}/.venv"
"${BRIDGE_DIR}/.venv/bin/pip" install --upgrade pip
"${BRIDGE_DIR}/.venv/bin/pip" install "${BRIDGE_DIR}"
chown -R weatherbridge:weatherbridge "${BRIDGE_DIR}"

echo "==> Writing /etc/default/weatherbridge (only if it doesn't already exist)"
if [[ ! -f /etc/default/weatherbridge ]]; then
    cat > /etc/default/weatherbridge <<'EOF'
# Secrets and station config for weatherbridge. Not tracked in git.
PWS_STATION_ID=KEXAMPLE1
PWS_API_KEY=CHANGEME
STATION_ELEVATION_M=250.0
UPLOAD_INTERVAL_SECONDS=60
# Optional: also upload to Weather Underground. Leave both unset to disable.
#WU_STATION_ID=KEXAMPLE2
#WU_API_KEY=CHANGEME
EOF
    chmod 600 /etc/default/weatherbridge
    chown weatherbridge:weatherbridge /etc/default/weatherbridge
    echo "    Created template. You must edit PWS_API_KEY before starting the service:"
    echo "      sudo nano /etc/default/weatherbridge"
else
    echo "    Already exists, leaving as-is."
fi

echo "==> Installing systemd units"
cp "${SYSTEMD_SRC}/weatherbridge.service" /etc/systemd/system/
cp "${SYSTEMD_SRC}/rtldavis.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable weatherbridge.service rtldavis.service

echo "==> Done."
echo "Next steps:"
echo "  1. sudo nano /etc/default/weatherbridge   # set PWS_API_KEY"
echo "  2. i2cdetect -y 1                         # confirm BME280 is visible (0x76 or 0x77)"
echo "  3. rtl_test -t                             # confirm the RTL-SDR dongle is detected"
echo "  4. sudo systemctl start weatherbridge rtldavis"
echo "  5. journalctl -u weatherbridge -u rtldavis -f"
