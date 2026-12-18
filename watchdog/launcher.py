import os
import subprocess
from pathlib import Path

pid = int(subprocess.check_output(
    ["systemctl", "show", "dispatcharr.service",
     "--property=MainPID", "--value"],
    text=True
).strip())

if pid <= 0:
    raise RuntimeError("Dispatcharr no esta activo")

raw = Path(f"/proc/{pid}/environ").read_bytes()
environment = {}

for item in raw.split(b"\0"):
    if b"=" in item:
        key, value = item.split(b"=", 1)
        environment[os.fsdecode(key)] = os.fsdecode(value)

for key in (
    "NOTIFY_SOCKET", "INVOCATION_ID",
    "JOURNAL_STREAM", "WATCHDOG_PID",
    "WATCHDOG_USEC", "LISTEN_PID",
    "LISTEN_FDS", "LISTEN_FDNAMES"
):
    environment.pop(key, None)

environment["WATCHDOG_MODE"] = os.environ.get(
    "WATCHDOG_MODE", "observe"
)

os.chdir("/opt/dispatcharr")

python = "/opt/dispatcharr/.venv/bin/python"

os.execve(
    python,
    [
        python,
        "/opt/dispatcharr/manage.py",
        "shell",
        "-c",
        "exec(open('/opt/dispatcharr-tools/watchdog/watchdog.py').read())"
    ],
    environment
)
