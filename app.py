"""Lab Search: small web app and JSON API. Start: uv run app.py, it opens http://127.0.0.1:8000 in the browser"""

import json
import os
import threading
import webbrowser
from pathlib import Path

from flask import Flask, abort, jsonify, request
from flask.json.provider import DefaultJSONProvider

BASE = Path(__file__).parent
app = Flask(__name__, static_folder="static")
json_format = DefaultJSONProvider(app)
json_format.ensure_ascii = False
json_format.sort_keys = False
app.json = json_format
CAN_ADD_CITIES = (BASE / "pipeline").exists()  # not in Docker: the image has only the finished data
if CAN_ADD_CITIES:
    import add_city

    app.register_blueprint(add_city.api)


def load(name):
    return json.loads((BASE / "data" / name).read_text("utf-8"))


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/api/catalog")
def catalog():
    """Cities, categories and features with their labels: the app builds its filters from this."""
    data, finished = load("catalog.json"), load("providers.json")["cities"]
    data["cities"] = [city for city in data["cities"] if city["id"] in finished]
    # Only the person at this computer can add a city, see add_city.py
    data["can_add_cities"] = CAN_ADD_CITIES and request.remote_addr in add_city.LOCAL
    return jsonify(data)


@app.get("/api/providers")
def providers():
    """All providers. Filters: ?region=berlin  &category=dexa|blood  &status=confirmed  &feature=thyroid&feature=iron"""
    region, category, status = (request.args.get(name) for name in ("region", "category", "status"))
    wanted = set(request.args.getlist("feature"))

    def fits(service):
        return (
            (not category or service["category"] == category)
            and (not status or service["status"] == status)
            and wanted <= {feature["id"] for feature in service["features"]}
        )

    data = load("providers.json")
    data["providers"] = [
        p for p in data["providers"] if (not region or p["region"] == region) and any(fits(s) for s in p["services"])
    ]
    data["count"] = len(data["providers"])
    data["operators"] = len({p["provider"] for p in data["providers"]})  # a chain counts once
    return jsonify(data)


@app.get("/api/providers/<provider_id>")
def provider(provider_id):
    for item in load("providers.json")["providers"]:
        if item["id"] == provider_id:
            return jsonify(item)
    abort(404)


if __name__ == "__main__":
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", 8000))
    if host == "127.0.0.1":  # not in Docker: there is no browser in the container
        opener = threading.Timer(1, webbrowser.open, [f"http://{host}:{port}"])  # one second later: the server is up
        opener.daemon = True  # if the port is taken, the app stops and no page opens
        opener.start()
    if CAN_ADD_CITIES and not add_city.saved_key():
        print("No Serper key is saved. The app works without it, only adding a city needs one.")
        print(f"Click the + next to the city to enter it. No key yet? Create a free account: {add_city.search.SIGN_UP}")
    app.run(host=host, port=port, load_dotenv=False)  # .env is only for the pipeline, see search.py
