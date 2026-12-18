# Watchdog

A systemd timer launches a short-lived checker inside Dispatcharr's Python environment. It scans Redis stream reservations, protects entries with observed activity, and only releases a stale candidate after repeated consistency checks.

Install `watchdog.py` and `launcher.py` at `/opt/dispatcharr-tools/watchdog/`; install the service and timer into `/etc/systemd/system/`. Enable the timer after reviewing `WATCHDOG_MODE=release`. The service expects Dispatcharr at `/opt/dispatcharr`, `dispatcharr.service`, Redis, and root access. Set execute permission on `launcher.py` only if invoking it directly; systemd calls it through Python.
