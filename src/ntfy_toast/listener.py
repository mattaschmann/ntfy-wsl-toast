# httpx streaming against ntfy /json endpoint. One function per responsibility:
# listen_to_topic (single pass) and listen_with_retry (infinite reconnect loop).

import json
import logging
import time

import httpx

from ntfy_toast.constants import STREAM_CONNECT_TIMEOUT, STREAM_READ_TIMEOUT
from ntfy_toast.toast import send_toast

log = logging.getLogger(__name__)


def listen_to_topic(
    server: str,
    topic: str,
    headers: dict[str, str],
    app_name: str,
) -> None:
    url = f"{server}/{topic}/json"
    timeout = httpx.Timeout(
        connect=STREAM_CONNECT_TIMEOUT,
        read=STREAM_READ_TIMEOUT,
        write=5.0,
        pool=5.0,
    )

    with (
        httpx.Client(timeout=timeout, headers=headers) as client,
        client.stream("GET", url) as response,
    ):
        response.raise_for_status()
        for line in response.iter_lines():
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("event") != "message":
                continue

            title = event.get("title") or topic
            message = event.get("message", "")
            priority = event.get("priority", 3)

            log.info("[%s] %s: %s", topic, title, message[:80])
            send_toast(
                title=f"[{app_name}] {title}",
                message=message,
                priority=priority,
            )


def listen_with_retry(
    server: str,
    topic: str,
    headers: dict[str, str],
    app_name: str,
    reconnect_delay: int,
) -> None:
    while True:
        try:
            listen_to_topic(server, topic, headers, app_name)
        except (httpx.HTTPError, Exception) as exc:  # noqa: BLE001
            log.warning(
                "[%s] connection lost: %s — reconnecting in %ds",
                topic,
                exc,
                reconnect_delay,
            )
            time.sleep(reconnect_delay)
