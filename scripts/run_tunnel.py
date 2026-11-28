#!/usr/bin/env python3
"""Run a tunnel command and forward the first HTTPS URL it prints to Telegram."""

import re
import subprocess
import sys


URL_PATTERN = re.compile(r"https://[^\s<>\"']+")


def main():
    command = sys.argv[1:]
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        raise SystemExit(
            'Usage: python scripts/run_tunnel.py -- ssh -t -R 80:localhost:8888 stable@proxy.tunnl.gg'
        )

    process = subprocess.Popen(
        command,
        stdin=None,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    published = set()
    try:
        for line in process.stdout:
            print(line, end="", flush=True)
            for candidate in URL_PATTERN.findall(line):
                url = candidate.rstrip(".,);]")
                if url in published:
                    continue
                published.add(url)
                result = subprocess.run(
                    ["docker", "compose", "run", "--rm", "telegram-bot", "--publish-link", url],
                    check=False,
                )
                if result.returncode:
                    print("Could not send the tunnel URL through Docker Compose.", file=sys.stderr)
    except KeyboardInterrupt:
        process.terminate()
    finally:
        process.wait()
    return process.returncode or 0


if __name__ == "__main__":
    raise SystemExit(main())
