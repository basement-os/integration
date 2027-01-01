# Basement OS for Home Assistant

Manages a [Basement OS](https://github.com/basement-os/os) host from Home Assistant: install apps with GPU support, change their settings, and update the host.

## Installation

Basement OS installs this integration together with Home Assistant. After the first login, Home Assistant reports the host under **Settings > Devices & services**. Confirm it, no code is needed.

For a Home Assistant that runs elsewhere, add this repository to HACS as a custom repository of the type "Integration", restart Home Assistant and add the integration "Basement OS". The pairing code is on the screen of the host.

## Features

- **Panel "Basement" in the sidebar:** store, options, logs, backups, GPUs, USB devices and the virtual machine
- **Web interfaces of apps:** open inside Home Assistant and can have their own sidebar entry
- **Devices and entities:** every app has a switch, a state, a restart button and an update. The host, its processor, drives and GPUs are devices with sensors: load, memory, temperature, power, transfer rates, fan and video encoder, as far as the hardware reports them
- **Discovery:** Home Assistant finds services of the apps, such as Piper or Whisper

Examples for automations are to stop a language model while a game runs, or to restart an app if its service fails.

## Access

Only administrators can manage the host. Apps with the required permission get access to the Home Assistant API through a separate system user. Removing the integration deletes this user.

## Development

```sh
python3.14 -m venv .venv
.venv/bin/pip install pytest-homeassistant-custom-component home-assistant-frontend ruff
.venv/bin/pytest
```

Licence: Apache 2.0
