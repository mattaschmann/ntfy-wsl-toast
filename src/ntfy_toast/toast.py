# WSL2→Windows toast bridge via powershell.exe + BurntToast. Non-blocking (Popen).
# PowerShell escaping: single quotes wrap strings; literal ' becomes ''.

import logging
import shutil
import subprocess

from ntfy_toast.constants import (
    MAX_MESSAGE_LENGTH,
    MAX_TITLE_LENGTH,
    PRIORITY_SOUND_MAP,
)

log = logging.getLogger(__name__)


def _escape_ps_single_quote(text: str) -> str:
    return text.replace("'", "''")


def _truncate(text: str, limit: int) -> str:
    return text[:limit] if len(text) > limit else text


def ensure_powershell() -> str:
    path = shutil.which("powershell.exe")
    if not path:
        raise RuntimeError(
            "powershell.exe not found. This tool must run inside WSL2 with Windows interop enabled."
        )
    return path


def send_toast(title: str, message: str, priority: int = 3) -> None:
    ps = ensure_powershell()

    title = _truncate(_escape_ps_single_quote(title), MAX_TITLE_LENGTH)
    message = _truncate(_escape_ps_single_quote(message), MAX_MESSAGE_LENGTH)

    sound = PRIORITY_SOUND_MAP.get(priority)
    sound_flag = f" -Sound '{sound}'" if sound else ""

    command = f"New-BurntToastNotification -Text '{title}', '{message}'{sound_flag}"

    log.debug("toast cmd: %s", command)
    subprocess.Popen(
        [ps, "-NoProfile", "-NonInteractive", "-Command", command],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
