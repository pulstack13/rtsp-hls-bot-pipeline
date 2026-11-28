#!/usr/bin/env python3
"""Send a camera tunnel URL to one Telegram chat and monitor its HLS endpoint."""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_FILE = Path(os.environ.get("TELEGRAM_STATE_FILE", ROOT / ".telegram_state.json"))
POLL_SECONDS = 60


def required_env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(f"Set the {name} environment variable first.")
    return value


TOKEN = required_env("TELEGRAM_BOT_TOKEN")
CHAT_ID = required_env("TELEGRAM_CHAT_ID")
API = f"https://api.telegram.org/bot{TOKEN}/"


def api(method, payload=None, timeout=35):
    data = urllib.parse.urlencode(payload or {}).encode()
    request = urllib.request.Request(API + method, data=data)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        result = json.loads(response.read().decode("utf-8"))
    if not result.get("ok"):
        raise RuntimeError(f"Telegram API error: {result}")
    return result["result"]


def load_state():
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def send(text):
    api("sendMessage", {"chat_id": CHAT_ID, "text": text, "disable_web_page_preview": "true"})


def normalize_url(value):
    parsed = urllib.parse.urlparse(value.strip())
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise ValueError("Use a public HTTPS tunnel URL without embedded credentials.")
    return value.strip().rstrip("/")


def endpoint_for(base_url):
    parsed = urllib.parse.urlparse(base_url)
    path = parsed.path.rstrip("/")
    if path.lower().endswith(".m3u8"):
        return base_url
    return urllib.parse.urlunparse(parsed._replace(path=path + "/camera/index.m3u8"))


def check_status(base_url):
    request = urllib.request.Request(endpoint_for(base_url), headers={"User-Agent": "camera-pipeline-status-check/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            sample = response.read(1024).lstrip()
            if response.status < 400 and sample.startswith(b"#EXTM3U"):
                return "online (HLS playlist responding)"
            if response.status < 400:
                return "reachable (response is not an HLS playlist)"
            return f"HTTP {response.status}"
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            return "reachable (authentication required)"
        return f"HTTP {error.code}"
    except Exception as error:
        return f"unreachable ({type(error).__name__})"


def publish_link(value):
    url = normalize_url(value)
    state = load_state()
    state["url"] = url
    state.pop("last_status", None)
    save_state(state)
    send(f"Camera tunnel link updated:\n{url}\n\nHLS endpoint: {endpoint_for(url)}")
    print("Tunnel link sent to the configured Telegram chat.")


def handle_update(update):
    message = update.get("message", {})
    chat = message.get("chat", {})
    if str(chat.get("id", "")) != CHAT_ID:
        return
    text = (message.get("text") or "").strip().split()
    if not text:
        return
    command = text[0].split("@", 1)[0].lower()
    state = load_state()
    if command == "/start" or command == "/help":
        send("Camera stream bot ready. Commands: /link and /status. Update the tunnel with the local publish-link command.")
    elif command == "/link":
        send(state.get("url", "No tunnel link saved yet. Publish one from the host computer."))
    elif command == "/status":
        if not state.get("url"):
            send("No tunnel link saved yet.")
        else:
            send(f"Tunnel endpoint: {check_status(state['url'])}\n{endpoint_for(state['url'])}")


def run_bot():
    offset = None
    next_check = 0
    state = load_state()
    previous_status = state.get("last_status")
    print("Telegram camera bot is running. Press Ctrl+C to stop.")
    while True:
        now = time.monotonic()
        if now >= next_check:
            state = load_state()
            if state.get("url"):
                status = check_status(state["url"])
                if previous_status is not None and status != previous_status:
                    send(f"Camera endpoint status changed: {previous_status} → {status}\n{endpoint_for(state['url'])}")
                previous_status = status
                state["last_status"] = status
                save_state(state)
            next_check = now + POLL_SECONDS
        for item in api("getUpdates", {"timeout": "20", "offset": str(offset or 0)}, timeout=30):
            offset = item["update_id"] + 1
            handle_update(item)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--publish-link":
        publish_link(sys.argv[2])
    elif len(sys.argv) == 1:
        run_bot()
    else:
        raise SystemExit("Usage: python scripts/telegram_bridge.py [--publish-link https://tunnel.example]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
