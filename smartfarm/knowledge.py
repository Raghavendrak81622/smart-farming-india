"""Load crop-specific references and derived ecological data without networking."""
from functools import lru_cache
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=8)
def read_json(path, modified):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read(path, default):
    path = Path(path)
    if not path.is_file():
        return default
    return read_json(str(path), path.stat().st_mtime_ns)


def metadata():
    return {entry["id"]: entry for entry in read(ROOT / "sources/crops.json", [])}


def ecology(crop):
    return read(ROOT / "data/processed/crop_catalog.json", {}).get(crop, {}).get("ecology")


def practices(crop):
    return read(ROOT / "sources/crop_practices.json", {}).get(crop)


def source_url(source_id):
    return next((entry["url"] for entry in read(ROOT / "sources/datasets.json", [])
                 if entry["id"] == source_id), None)


def crop_windows(state, crop, season=None):
    return [entry for entry in read(ROOT / "data/processed/crop_calendars.json", [])
            if entry["state"] == state and entry["crop"] == crop and
            (season is None or entry["season"] == season)]


MONTH_NAMES = {
    "jan": "January", "feb": "February", "mar": "March", "apr": "April",
    "may": "May", "jun": "June", "jul": "July", "aug": "August",
    "sep": "September", "oct": "October", "nov": "November", "dec": "December",
}


def readable_window(text):
    import re
    months = [MONTH_NAMES[match[:3].lower()] for match in re.findall(
        r"Jan\w*|Feb\w*|Mar\w*|Apr\w*|May|Jun\w*|Jul\w*|Aug\w*|Sep\w*|Oct\w*|Nov\w*|Dec\w*", text or "", re.I)]
    months = list(dict.fromkeys(months))
    return " to ".join(months) if months else "Confirm the local window."


def generic_guide(crop):
    data = metadata()[crop]
    facts = practices(crop)
    env = ecology(crop)
    if facts is None:
        return None
    if data["perennial"]:
        duration = "Perennial crop. Confirm years to first commercial harvest and the productive life of the local variety."
    elif env and env["days_min"] and env["days_max"]:
        duration = f"About {env['days_min']:g}–{env['days_max']:g} days in the species reference. Local varieties and systems differ."
    else:
        duration = "Insufficient data for a locally verified duration."
    return {
        "duration": duration, "water": "Confirm crop-stage water access and drainage with the local package.",
        "soil": "Use the crop-specific soil and drainage reference and confirm field texture.",
        "land": facts["land"], "seed": facts["seed"], "sow": facts["sow"],
        "irrigation": "Use field moisture and the local variety package to schedule establishment and reproductive-stage supply.",
        "harvest": facts["harvest"], "source": source_url(facts["source_id"]),
        "scope": facts["scope"],
    }
