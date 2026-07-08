# rtldavis-raspberrypi

[![CI](https://github.com/cronus42/rtldavis-raspberrypi/actions/workflows/ci.yml/badge.svg)](https://github.com/cronus42/rtldavis-raspberrypi/actions/workflows/ci.yml)
[![License: GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-blue.svg)](LICENSE)

Raspberry Pi weather station: receives Davis Vantage Pro2 packets over
RTL-SDR via [rtldavis](https://github.com/nathanmsmith/rtldavis), merges
them with BME280 pressure/temperature/humidity readings, and uploads
combined observations to [PWSweather](https://www.pwsweather.com/) and,
optionally, [Weather Underground](https://www.wunderground.com/).

## Layout
- `rtldavis/` — unmodified upstream clone (gitignored; not part of this repo)
- `bridge/` — Python package (`weatherbridge`) that receives rtldavis' JSON
  output, reads the BME280 over I2C, and uploads to PWSweather (and
  optionally Wunderground)
- `provisioning/` — scripts to deploy and configure the Pi
- `systemd/` — unit files for `weatherbridge` and `rtldavis`

## Hardware
- Raspberry Pi 3
- RTL-SDR USB dongle, receiving from a Davis Vantage Pro2 ISS (transmitter
  ID 0, US frequency band)
- BME280 sensor on the I2C header (address 0x76 or 0x77)

## Setup
1. Flash Raspberry Pi OS and prepare the boot partition's cloud-init files
   (`user-data`, `network-config`, `config.txt`) — see `provisioning/`.
2. Boot the Pi, confirm it's reachable over SSH and WiFi.
3. From this machine: `provisioning/deploy.sh <user>@<pi-host>`
4. On the Pi: edit `/etc/default/weatherbridge` and fill in your own
   `PWS_STATION_ID`, `PWS_API_KEY`, and `STATION_ELEVATION_M` (the
   template values are placeholders and must be replaced with your
   PWSweather station's real credentials and elevation), then run
   `sudo systemctl start weatherbridge rtldavis`.
5. Optional: to also upload to Weather Underground, set `WU_STATION_ID`
   and `WU_API_KEY` in `/etc/default/weatherbridge` to your WU station's
   credentials. Both must be set together; leaving both unset disables
   the WU upload.

## Development
The `bridge/` package has its own venv and tooling:

```
cd bridge
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/mypy weatherbridge
```

## Secrets
The PWSweather and Wunderground API keys and WiFi credentials are never
committed to this repository. They live only in `/etc/default/weatherbridge`
on the Pi and in the SD card's boot partition, respectively.

## License
GPL-3.0. See [LICENSE](LICENSE).

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).
