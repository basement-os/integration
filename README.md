# Basement OS for Home Assistant

Shows the hardware of a [Basement OS](https://github.com/basement-os/os) host in Home Assistant and assigns GPUs to apps.

Basement OS answers Home Assistant like the Supervisor. Apps, backups, network storage and updates are therefore on the usual pages under **Settings**. This integration adds what the Supervisor does not know.

## Installation

There is nothing to install. Basement OS brings the integration and sets it up after the first start. It does not work on other systems.

## Features

- **Hardware:** the host, its processor, drives and GPUs are devices with sensors for load, memory, temperature, power, transfer rates, fan and video encoder, as far as the hardware reports them. Temperatures and fan speeds (rpm) of the mainboard belong to the host
- **GPU for apps:** every app that asks for a GPU has a selection "GPU for …" on the device "Basement OS": no GPU, automatic or a certain one. A running app restarts after a change
- **Models:** language models and voices of apps such as [Models](https://github.com/basement-os/apps) become agents in Home Assistant without further steps. What you change or delete afterwards stays that way
- **SSH access:** **Configure** on the integration page holds the public keys that may log in to the host

## Development

```sh
python3.14 -m venv .venv
.venv/bin/pip install pytest-homeassistant-custom-component ruff
.venv/bin/python tests/requirements.py > requirements.txt && .venv/bin/pip install -r requirements.txt
.venv/bin/pytest
```

Licence: Apache 2.0
