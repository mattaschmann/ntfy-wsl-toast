# ntfy-wsl-toast

A lightweight Python client that subscribes to [ntfy.sh](https://ntfy.sh) topics and delivers native Windows 11 toast notifications via BurntToast — designed to run inside WSL2.

```
ntfy.sh  →  [httpx stream]  →  listener (WSL2)  →  powershell.exe + BurntToast  →  Windows 11 toast
```

## Features

- Subscribe to multiple ntfy topics simultaneously
- Priority-based notification sounds (urgent, high, default)
- Automatic reconnection on network failures
- Token and basic auth support (secrets via environment variables)
- Log rotation built-in
- Installable as a CLI tool via `uv`

## Requirements

- WSL2 with Windows interop enabled (`powershell.exe` accessible)
- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
- [BurntToast](https://github.com/Windos/BurntToast) PowerShell module on the Windows host

## Install

### 1. Install BurntToast (from WSL2)

```bash
powershell.exe -Command "Install-Module -Name BurntToast -Force -Scope CurrentUser"
```

Verify:

```bash
powershell.exe -Command "New-BurntToastNotification -Text 'BurntToast', 'It works!'"
```

### 2. Install ntfy-wsl-toast

```bash
git clone https://github.com/mattaschmann/ntfy-wsl-toast.git
cd ntfy-wsl-toast
uv tool install .          # install from local checkout
uv tool install . --force  # reinstall after code changes
```

Or run directly from source during development:

```bash
uv run ntfy-wsl-toast
```

## Configuration

Create `~/.config/ntfy-wsl-toast/config.json`:

```json
{
  "server": "https://ntfy.sh",
  "topics": ["my-topic"],
  "reconnect_delay_seconds": 5,
  "app_name": "ntfy"
}
```

Auth is handled via environment variables (never put secrets in the config file):

```bash
export NTFY_TOKEN="tk_..."        # token auth
# or
export NTFY_USERNAME="user"       # basic auth
export NTFY_PASSWORD="pass"
```

## Usage

```bash
ntfy-wsl-toast                        # start listening (uses ~/.config/ntfy-wsl-toast/config.json)
ntfy-wsl-toast --test                 # fire a test toast to verify the bridge
ntfy-wsl-toast --topics alerts,logs   # override topics at runtime
ntfy-wsl-toast --config ./my.json     # use a custom config path
```

## Priority → Sound Mapping

| ntfy priority | BurntToast sound |
|---------------|-----------------|
| urgent (5)    | Alarm2          |
| high (4)      | Reminder        |
| default/low/min (3/2/1) | system default |

## Development

```bash
uv sync                          # install deps
uv run ntfy-wsl-toast --test         # verify bridge
uv run ruff check src/           # lint
uv run ruff format --check src/  # format check
uv run mypy src/                 # type check
```

## License

MIT
