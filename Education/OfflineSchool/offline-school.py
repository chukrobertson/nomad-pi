#!/usr/bin/env python3
import subprocess
import time
from urllib.request import urlopen

choice = subprocess.run(
    [
        "zenity",
        "--list",
        "--title=Offline School",
        "--text=Khan Academy exercises and local learning progress",
        "--column=Action",
        "Open school",
        "Stop school and free memory",
        "--height=300",
        "--width=340",
    ],
    capture_output=True,
    text=True,
)
if choice.returncode:
    raise SystemExit

if choice.stdout.strip().startswith("Stop"):
    result = subprocess.run(
        ["systemctl", "--user", "stop", "offline-school.service"],
        capture_output=True,
        text=True,
    )
    if result.returncode:
        detail = (result.stderr or result.stdout or "systemctl stop failed").strip()
        subprocess.run(
            ["zenity", "--error", "--text", f"Offline School did not stop.\n{detail}"]
        )
        raise SystemExit(1)
    subprocess.run(
        ["zenity", "--info", "--text", "Offline School stopped. Your lessons and progress are saved."]
    )
else:
    result = subprocess.run(
        ["systemctl", "--user", "start", "offline-school.service"],
        capture_output=True,
        text=True,
    )
    if result.returncode:
        detail = (result.stderr or result.stdout or "systemctl start failed").strip()
        subprocess.run(
            ["zenity", "--error", "--text", f"School did not start.\n{detail}"]
        )
        raise SystemExit(1)
    for _ in range(240):
        try:
            with urlopen("http://127.0.0.1:8082/", timeout=1) as response:
                if response.status == 200:
                    break
        except OSError:
            pass
        time.sleep(0.5)
    else:
        subprocess.run(
            [
                "zenity",
                "--error",
                "--text=School did not start. Check the offline-school service log with:\n"
                "journalctl --user -u offline-school.service -n 30",
            ]
        )
        raise SystemExit(1)
    subprocess.Popen(["xdg-open", "http://127.0.0.1:8082/"])
