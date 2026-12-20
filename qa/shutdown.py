"""Run with the installed test environment from a disposable repo root."""

import os
import signal
import subprocess
import time
import urllib.request

s = subprocess.Popen(
    ["sh", "start.sh"],
    env=dict(os.environ, DRISHTI_HEADLESS="1"),
    stdout=subprocess.PIPE,
    text=True,
)
try:
    url = s.stdout.readline().split("open ")[1].split()[0]
    for _ in range(40):
        try:
            print("Loopback", urllib.request.urlopen(url).status)
            break
        except OSError:
            time.sleep(0.2)
    else:
        raise AssertionError("No server")
    s.send_signal(signal.SIGINT)
    assert s.wait(timeout=8) == 0
    try:
        urllib.request.urlopen(url)
    except OSError:
        print("Interrupt exited normally, port released")
    else:
        raise AssertionError("Port occupied")
finally:
    if s.poll() is None:
        s.kill()
