# Priority→BurntToast sound map, truncation limits, stream timeouts.

PRIORITY_SOUND_MAP: dict[int, str | None] = {
    5: "Alarm2",
    4: "Reminder",
    3: None,
    2: None,
    1: None,
}

MAX_TITLE_LENGTH = 60
MAX_MESSAGE_LENGTH = 200

STREAM_CONNECT_TIMEOUT = 10.0
STREAM_READ_TIMEOUT = 90.0
