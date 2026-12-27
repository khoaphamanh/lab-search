"""The part of the web app that adds a city: it asks for a Serper key and starts pipeline/run.py in the background.

Only for the person at this computer: other devices in the Wi-Fi must not spend credits or change the key, so every
request has to come from this computer. The key is written into .env and never sent back to the browser.
"""

import json
import subprocess
import sys
import threading
from collections import deque
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from flask import Blueprint, abort, jsonify, request

ROOT = Path(__file__).parent
sys.path.append(str(ROOT / "pipeline"))  # its scripts import each other by their short names

from run import STEPS, cities, look_up  # noqa: E402
from verify import has_claude  # noqa: E402

import search  # noqa: E402
from search import MAX_CREDITS, credits_left, saved_key  # noqa: E402

LOCAL = ("127.0.0.1", "::1", "localhost")
api = Blueprint("add_city", __name__)
lock = threading.Lock()
# One city at a time. state: "none", "running", "done" or "failed"
job: dict[str, Any] = {"state": "none", "city": None, "step": 0, "steps": len(STEPS), "log": deque(maxlen=6)}


@api.before_request
def only_this_computer():
    """The second check stops a website that points its own domain to this computer."""
    if request.remote_addr not in LOCAL or urlsplit(f"//{request.host}").hostname not in LOCAL:
        abort(403)


def error(name, status=400):
    """The app has a text for each of these names."""
    return jsonify({"error": name}), status


@api.get("/api/setup")
def setup():
    """What is ready on this computer, and how good the regular expressions are."""
    key = saved_key()
    try:
        credits_now = credits_left(key) if key else None
    except OSError:
        credits_now = None
    rules = json.loads((ROOT / "data/regex_rules.json").read_text("utf-8"))
    return jsonify(
        {
            # "saved" is also true for a key that Serper does not know any more
            **{"saved": bool(key), "key": credits_now is not None, "credits": credits_now, "needed": MAX_CREDITS},
            **{"claude": has_claude(), "compared": rules["compared"], "job": status()},
        }
    )


@api.post("/api/setup/key")
def save_key():
    key = str(request.get_json().get("key", "")).strip()
    try:
        left = credits_left(key)
    except OSError:
        return error("offline", 502)
    if left is None:
        return error("keyWrong")
    search.save_key(key)
    return jsonify({"credits": left})


@api.delete("/api/setup/key")
def delete_key():
    with lock:
        if job["state"] == "running":  # its next steps still need the key
            return error("busy", 409)
        search.delete_key()
    if saved_key():  # from the environment variable, this program cannot remove it there
        return error("keyOutside", 409)
    return jsonify({})


@api.get("/api/setup/city")
def find_city():
    """The city that belongs to a name. "known" is true if the app already shows it."""
    name = request.args.get("name", "").strip()
    try:
        city = look_up(name) if name else None
    except OSError:
        return error("offline", 502)
    if not city:
        return error("cityUnknown", 404)
    return jsonify({**{key: city[key] for key in ("id", "country", "label")}, "known": city["id"] in finished()})


def finished():
    return json.loads((ROOT / "data/providers.json").read_text("utf-8"))["cities"]


def status():
    return {**job, "log": list(job["log"])}


@api.get("/api/setup/job")
def progress():
    return jsonify(status())


@api.post("/api/setup/city")
def start():
    wanted = request.get_json()
    try:
        city = look_up(str(wanted.get("name", "")).strip())
    except OSError:
        return error("offline", 502)
    if not city:
        return error("cityUnknown", 404)
    if city["id"] in finished():
        return error("cityKnown")
    if wanted.get("method") not in ("opus", "regex"):
        return error("method")
    with lock:
        if job["state"] == "running":
            return error("busy", 409)
        job.update(state="running", city={"id": city["id"], "label": city["label"]}, step=0)
        job["log"].clear()
    command = [sys.executable, "-u", str(ROOT / "pipeline/run.py"), city["label"]["de"], f"--{wanted['method']}"]
    process = subprocess.Popen(
        command,
        cwd=ROOT,
        stdin=subprocess.DEVNULL,  # nobody can answer a question here
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
    )
    threading.Thread(target=follow, args=[process], daemon=True).start()
    return jsonify(status()), 202


def follow(process):
    """Read what run.py prints until it ends."""
    for line in process.stdout:
        if line.startswith("Step ") and " of " in line:
            number = line.split()[1]
            if number.isdigit():
                job["step"] = int(number)
        if line.strip():
            job["log"].append(line.strip()[:200])
    done = process.wait() == 0 and job["city"]["id"] in {city["id"] for city in cities()}
    job["state"] = "done" if done else "failed"
