"""Saves a trimmed copy of the launch schedule for the Azimuth app to site/launches.json.

Exit code 0 with no file written means The Space Devs asked us to wait; the last copy stays live.
"""
import datetime
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("LL_BASE", "https://ll.thespacedevs.com/2.3.0/")
KEY = os.environ.get("LL_KEY", "")

LINKS = [{"priority": 1, "source": 1, "title": 1, "url": 1}]
AGENCY = {"id": 1, "name": 1, "abbrev": 1, "description": 1, "country": [{"name": 1}], "info_url": 1, "wiki_url": 1}
# Only the fields the app reads. Images are left out on purpose: many aren't licensed for reuse.
FIELDS = {
    "id": 1, "name": 1, "net": 1, "window_start": 1, "window_end": 1, "webcast_live": 1, "infographic": 1,
    "probability": 1, "weather_concerns": 1, "failreason": 1, "last_updated": 1,
    "status": {"id": 1, "name": 1, "description": 1},
    "net_precision": {"name": 1, "abbrev": 1, "description": 1},
    "launch_service_provider": AGENCY,
    "rocket": {
        "configuration": {
            "id": 1, "name": 1, "families": [{"name": 1}], "full_name": 1, "manufacturer": {"id": 1, "name": 1},
            "description": 1, "min_stage": 1, "max_stage": 1, "length": 1, "diameter": 1, "launch_mass": 1,
            "leo_capacity": 1, "gto_capacity": 1, "info_url": 1, "wiki_url": 1,
        },
        "launcher_stage": [{
            "launcher": {"serial_number": 1}, "launcher_flight_number": 1,
            "landing": {"attempt": 1, "landing_location": {"name": 1}},
        }],
    },
    "mission": {
        "id": 1, "name": 1, "description": 1, "type": 1, "orbit": {"name": 1, "abbrev": 1},
        "info_urls": LINKS, "vid_urls": LINKS,
    },
    "pad": {
        "id": 1, "name": 1, "latitude": 1, "longitude": 1, "map_url": 1,
        "location": {"id": 1, "name": 1, "celestial_body": {"id": 1}},
    },
    "timeline": [{"relative_time": 1, "type": {"abbrev": 1, "description": 1}}],
    "vid_urls": LINKS, "info_urls": LINKS,
}


def trim(value, shape):
    if value is None or shape == 1:
        return value
    if isinstance(shape, list):
        return [trim(item, shape[0]) for item in value]
    return {key: trim(value[key], inner) for key, inner in shape.items() if value.get(key) is not None}


def from_earth(launch):
    body = ((launch.get("pad") or {}).get("location") or {}).get("celestial_body") or {}
    return body.get("id", 1) == 1


def fetch(path):
    headers = {"Accept": "application/json", "User-Agent": "launch-data"}
    if KEY:
        headers["Authorization"] = f"Token {KEY}"
    with urllib.request.urlopen(urllib.request.Request(BASE + path, headers=headers), timeout=60) as response:
        return json.load(response)["results"]


def build(upcoming, recent, now):
    feed = {
        "updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "The Space Devs, https://thespacedevs.com",
        "upcoming": [trim(item, FIELDS) for item in upcoming if from_earth(item)],
        "recent": [trim(item, FIELDS) for item in recent if from_earth(item)],
    }
    # Better to keep the last good copy than publish a broken one.
    if len(feed["upcoming"]) < 5:
        raise SystemExit(f"Only {len(feed['upcoming'])} upcoming launches, not publishing.")
    for item in feed["upcoming"] + feed["recent"]:
        if not all(item.get(key) for key in ("id", "name", "net", "status")):
            raise SystemExit(f"Incomplete launch {item.get('id')}, not publishing.")
    return feed


def main():
    try:
        upcoming = fetch("launches/upcoming/?limit=30&mode=detailed&ordering=net")
        recent = fetch("launches/previous/?limit=15&mode=detailed&ordering=-net")
    except urllib.error.HTTPError as error:
        if error.code == 429:
            print("The Space Devs asked us to wait. Keeping the last copy.")
            return
        raise
    feed = build(upcoming, recent, datetime.datetime.now(datetime.timezone.utc))
    target = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "site") / "launches.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(feed, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(feed['upcoming'])} upcoming, {len(feed['recent'])} recent, {target.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
