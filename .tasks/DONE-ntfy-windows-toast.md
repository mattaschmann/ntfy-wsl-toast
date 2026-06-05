# ntfy.sh → Windows 11 Toast Notification Client (WSL2)

## Goal
A Python script running inside WSL2 that subscribes to one or more ntfy.sh topics via SSE
and fires native Windows 11 toast notifications on the host by shelling out to
`powershell.exe` with BurntToast. Runs persistently in the background with automatic reconnection.

## Architecture
```
ntfy.sh  →  [SSE stream]  →  ntfy_toast.py (WSL2 Python)  →  powershell.exe BurntToast  →  Windows 11 toast
```

---

## Phase 1: Windows Host Setup

- [ ] Install the BurntToast PowerShell module from WSL2:
  ```bash
  powershell.exe -Command "Install-Module -Name BurntToast -Force -Scope CurrentUser"
  ```
  *(Installing from a native Windows PowerShell terminal may fail due to PSGallery trust
  prompts that don't render properly. The WSL2 interop command above works reliably.)*
- [ ] Verify it works with a test toast:
  ```bash
  powershell.exe -Command "New-BurntToastNotification -Text 'BurntToast', 'It works!'"
  ```
- [ ] Confirm Windows notifications are not blocked: **Settings → System → Notifications**,
  ensure notifications are on and PowerShell is not blocked

---

## Phase 2: WSL2 Project Setup

- [ ] Create a project folder in WSL2, e.g. `~/ntfy-toast/`
- [ ] Create and activate a virtual environment:
  ```bash
  python3 -m venv .venv && source .venv/bin/activate
  ```
- [ ] Install dependencies:
  ```bash
  pip install requests
  ```
  *(No Windows toast library needed — toasts are fired via `powershell.exe` on the host)*
- [ ] Confirm `powershell.exe` is reachable from WSL2:
  ```bash
  powershell.exe -Command "Write-Host 'hello from WSL'"
  ```
- [ ] Create `config.json` in the project folder (see schema below)
- [ ] Create the main script `ntfy_toast.py`

### `config.json` schema
```json
{
  "server": "https://ntfy.sh",
  "topics": ["your-topic-name"],
  "username": null,
  "password": null,
  "token": null,
  "reconnect_delay_seconds": 5,
  "app_name": "ntfy"
}
```

---

## Phase 3: Core Script — `ntfy_toast.py`

- [ ] Load `config.json` from the same directory as the script at startup
- [ ] Build auth headers from config:
  - [ ] Token auth: `Authorization: Bearer <token>`
  - [ ] Basic auth: pass `auth=(username, password)` to `requests.get`
  - [ ] No auth: omit both
- [ ] Implement `send_toast(app_name, title, message, priority)` that calls `powershell.exe`:
  - [ ] Escape single quotes in title and message (replace `'` with `''`) before interpolating into PowerShell string
  - [ ] Build a PowerShell command string:
    ```python
    cmd = [
        "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
        f"New-BurntToastNotification -Text '{title}', '{message}'"
    ]
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ```
  - [ ] Use `Popen` (not `run`) so the script does not block waiting for the toast to dismiss
  - [ ] Map ntfy priority to BurntToast sound using `-Sound` parameter:
    - `urgent` (5) → `'Alarm2'`
    - `high` (4) → `'Reminder'`
    - `default` (3) / `low` (2) / `min` (1) → omit `-Sound` (system default)
- [ ] Implement `listen_to_topic(server, topic, headers)` that:
  - [ ] Opens a streaming GET to `{server}/{topic}/json` with `stream=True` and `timeout=(10, 90)`
  - [ ] Iterates `response.iter_lines()`
  - [ ] Skips empty lines
  - [ ] Parses each line as JSON, skips if `event != "message"`
  - [ ] Extracts `title` (falls back to topic name if absent), `message`, and `priority`
  - [ ] Calls `send_toast` for each valid message event
- [ ] Implement `listen_with_retry(server, topic, headers, delay)`:
  - [ ] Wraps `listen_to_topic` in `while True` / `try-except`
  - [ ] Catches `requests.exceptions.RequestException` and bare `Exception`
  - [ ] Logs timestamp + error + "reconnecting in Xs..." to stdout on failure
  - [ ] Sleeps `delay` seconds before retrying
- [ ] Support multiple topics:
  - [ ] Spawn one `threading.Thread` per topic, each running `listen_with_retry`
  - [ ] Set threads as `daemon=True` so Ctrl+C exits cleanly
  - [ ] Print a startup message listing server and active topics
- [ ] Handle `KeyboardInterrupt` in `__main__` gracefully (print "Shutting down" and exit)

---

## Phase 4: Robustness

- [ ] Truncate message body to 200 characters before sending to BurntToast to avoid rendering issues
- [ ] Truncate title to 60 characters for the same reason
- [ ] If `powershell.exe` is not found (e.g. running outside WSL2 by mistake), log a clear error and exit
- [ ] Log each received notification to stdout with timestamp, topic, title, and truncated message

---

## Phase 5: Startup / Persistence (WSL2)

The script must be started when WSL2 launches. Choose one:

### Option A — Windows Task Scheduler launching WSL (recommended)
- [ ] On the Windows side, open Task Scheduler → Create Basic Task
- [ ] Trigger: "When I log on"
- [ ] Action: Start a program → `wsl.exe`
- [ ] Arguments: `-d <YourDistroName> -- bash -c "cd ~/ntfy-toast && source .venv/bin/activate && python ntfy_toast.py >> ~/ntfy-toast/ntfy.log 2>&1"`
- [ ] Check "Run whether user is logged on or not" is NOT set (needs desktop session for toasts)
- [ ] Test by logging off and back on, confirming the process is running via `ps aux | grep ntfy`

### Option B — WSL2 shell profile
- [ ] Add to `~/.bashrc` or `~/.zshrc` (runs when you open a terminal, not on login):
  ```bash
  # Start ntfy-toast in background if not already running
  if ! pgrep -f ntfy_toast.py > /dev/null; then
    nohup bash -c "cd ~/ntfy-toast && source .venv/bin/activate && python ntfy_toast.py" \
      >> ~/ntfy-toast/ntfy.log 2>&1 &
  fi
  ```

---

## Phase 6: Testing

- [ ] Start the script manually first to verify it works:
  ```bash
  cd ~/ntfy-toast && source .venv/bin/activate && python ntfy_toast.py
  ```
- [ ] Send a basic test notification from WSL2:
  ```bash
  curl -d "hello from WSL" https://ntfy.sh/your-topic-name
  ```
- [ ] Verify a Windows 11 toast appears within a few seconds
- [ ] Test with title and priority:
  ```bash
  curl -H "Title: Alert" -H "Priority: urgent" -d "urgent message" https://ntfy.sh/your-topic-name
  ```
- [ ] Test single-quote escaping (should not crash PowerShell):
  ```bash
  curl -d "it's a test with apostrophes" https://ntfy.sh/your-topic-name
  ```
- [ ] Simulate disconnect: stop/start your network or kill the script and restart; confirm reconnection log appears
- [ ] Check `~/ntfy-toast/ntfy.log` for clean output after running for a few minutes

---

## Phase 7: Optional Enhancements

- [ ] Add a `--test` flag that fires a dummy toast immediately without connecting to ntfy
  (useful for verifying the BurntToast bridge works after a reboot)
- [ ] Support the ntfy `click` field: pass a `-ActivatedAction` or `-AppLogo` to BurntToast,
  or open the URL via `Start-Process` when the toast is clicked
- [ ] Support ntfy `tags` field: prepend matching emoji to the toast title
- [ ] Rotate/cap `ntfy.log` to avoid unbounded growth (use Python's `logging.handlers.RotatingFileHandler`)
- [ ] Add a `--topics` CLI flag to override config topics at runtime without editing JSON
- [ ] Write a `requirements.txt` for reproducibility: `pip freeze > requirements.txt`

---

## Implementation Plan

- [x] Generate `AGENTS.md` adapted from dnd project philosophy, retargeted to Python/uv/ntfy-toast stack
- [x] Scaffold uv package: `pyproject.toml` (httpx, pydantic, pydantic-settings, typer, ruff, mypy), src layout, `uv sync`
- [x] `src/ntfy_toast/constants.py`: priority→BurntToast sound map, title/message truncation limits, stream timeouts
- [x] `src/ntfy_toast/config.py`: pydantic-settings model with JSON source + env-var overrides; `config.example.json`
- [x] `src/ntfy_toast/toast.py`: `send_toast()` — single-quote escaping, truncation, priority→`-Sound`, non-blocking `Popen` to `powershell.exe`; detect missing powershell.exe
- [x] `src/ntfy_toast/listener.py`: `listen_to_topic()` (httpx stream `/json`, parse events) + `listen_with_retry()` (reconnect loop)
- [x] `src/ntfy_toast/cli.py`: typer app — `RotatingFileHandler` logging, auth header builder, daemon thread per topic, `--test`, `--topics`, graceful `KeyboardInterrupt`
- [x] Verify: `uv run ntfy-toast --test` fires toast; ruff + mypy clean
- [x] (Manual) Phase 1: Install BurntToast in Windows PowerShell + verify notifications enabled
- [ ] (Manual) Phase 5: Task Scheduler or shell profile for auto-start
- [x] (Manual) Phase 6: Live curl tests against real ntfy topic
- [ ] (Optional) ntfy `tags` → emoji prefix in toast title
- [ ] (Optional) ntfy `click` → `Start-Process` URL action on toast click
