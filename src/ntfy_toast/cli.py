# Typer CLI entry point. Sets up logging, spawns listener threads, handles --test/--topics.

import logging
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Annotated

import typer

from ntfy_toast.config import NtfyConfig, load_config
from ntfy_toast.listener import listen_with_retry
from ntfy_toast.toast import ensure_powershell, send_toast

app = typer.Typer(add_completion=False)

CONFIG_DIR = Path.home() / ".config" / "ntfy-wsl-toast"
DEFAULT_CONFIG = CONFIG_DIR / "config.json"
LOG_FILE = CONFIG_DIR / "ntfy.log"
LOG_MAX_BYTES = 5 * 1024 * 1024
LOG_BACKUP_COUNT = 3


def _setup_logging() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    handlers: list[logging.Handler] = [
        logging.StreamHandler(),
        RotatingFileHandler(LOG_FILE, maxBytes=LOG_MAX_BYTES, backupCount=LOG_BACKUP_COUNT),
    ]
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=handlers,
    )


def _build_headers(config: NtfyConfig) -> dict[str, str]:
    headers: dict[str, str] = {}
    if config.token:
        headers["Authorization"] = f"Bearer {config.token}"
    elif config.username and config.password:
        import base64

        creds = base64.b64encode(f"{config.username}:{config.password}".encode()).decode()
        headers["Authorization"] = f"Basic {creds}"
    return headers


@app.command()
def main(
    test: Annotated[bool, typer.Option("--test", help="Fire a dummy toast and exit")] = False,
    topics: Annotated[
        str | None, typer.Option("--topics", help="Comma-separated topic override")
    ] = None,
    config_file: Annotated[Path, typer.Option("--config", "-c", help="Path to config.json")] = (
        DEFAULT_CONFIG
    ),
) -> None:
    _setup_logging()
    log = logging.getLogger("ntfy_toast")

    ensure_powershell()

    config = load_config(config_file)

    if test:
        send_toast(
            title=f"[{config.app_name}] Test",
            message="BurntToast bridge is working!",
            priority=4,
        )
        typer.echo("Test toast sent.")
        raise typer.Exit()

    active_topics = [t.strip() for t in topics.split(",")] if topics else config.topics
    if not active_topics:
        typer.echo(
            "No topics configured. Use --topics or set topics in config.json.",
            err=True,
        )
        raise typer.Exit(code=1)

    headers = _build_headers(config)

    log.info(
        "Starting ntfy-toast | server=%s | topics=%s",
        config.server,
        active_topics,
    )
    typer.echo(f"Listening on {config.server} for topics: {', '.join(active_topics)}")

    threads: list[threading.Thread] = []
    for topic in active_topics:
        t = threading.Thread(
            target=listen_with_retry,
            args=(
                config.server,
                topic,
                headers,
                config.app_name,
                config.reconnect_delay,
            ),
            daemon=True,
            name=f"listener-{topic}",
        )
        t.start()
        threads.append(t)

    try:
        for t in threads:
            t.join()
    except KeyboardInterrupt:
        log.info("Shutting down.")
        typer.echo("\nShutting down.")
