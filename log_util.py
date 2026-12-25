# log_util.py
# Tiny logger: log() prints and buffers a line, flush_log() appends the buffer to a file.

import time

LOG_LINES: list[str] = []               # global state, shared by everyone who imports this


def log(message: str) -> None:
    """Print a timestamped line and keep it for flush_log()."""
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {message}"
    LOG_LINES.append(line)
    print(line)


def flush_log(path: str) -> None:
    """Append buffered lines to the file at path and clear the buffer."""
    with open(path, "a", encoding="utf-8") as f:
        for line in LOG_LINES:
            f.write(line + "\n")
    LOG_LINES.clear()
