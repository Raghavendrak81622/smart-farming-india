"""Reproducible public downloads with immutable originals and recorded checksums."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "sources" / "datasets.json"
RAW = ROOT / "data" / "raw"


def registry():
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def validate_format(body, source):
    if source["format"] == "pdf" and not body.lstrip().startswith(b"%PDF-"):
        raise ValueError("The source returned a non-PDF response.")
    if source["format"] in {"csv", "json"} and body.lstrip().lower().startswith((b"<!doctype", b"<html")):
        raise ValueError("The source returned HTML instead of structured data.")


def download(source, raw=RAW):
    folder = raw / source["id"]
    folder.mkdir(parents=True, exist_ok=True)
    pointer = folder / "latest.json"
    if pointer.is_file():
        record = json.loads(pointer.read_text(encoding="utf-8"))
        path = folder / record["file"]
        if not path.is_file() or sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError("The cached original failed its checksum for " + source["id"])
        if record["url"] == source["url"]:
            validate_format(path.read_bytes(), source)
            return path, record
    request = Request(source["url"], headers={"User-Agent": "Fieldwise-DataResearch/1.0", "Accept": "*/*"})
    with urlopen(request, timeout=35) as response:
        body = response.read(64 * 1024 * 1024 + 1)
        content_type = response.headers.get_content_type()
    if not body or len(body) > 64 * 1024 * 1024:
        raise ValueError("Empty source or source over the 64 MB acquisition limit.")
    validate_format(body, source)
    digest = sha256(body).hexdigest()
    path = folder / (digest + "." + source["format"])
    if not path.exists():
        path.write_bytes(body)
    record = {
        **source, "file": path.name, "sha256": digest, "bytes": len(body),
        "content_type": content_type, "acquired_at": datetime.now(timezone.utc).isoformat(),
    }
    pending = pointer.with_suffix(".pending")
    pending.write_text(json.dumps(record, indent=2), encoding="utf-8")
    pending.replace(pointer)
    return path, record


def source_path(source_id):
    pointer = RAW / source_id / "latest.json"
    if not pointer.is_file():
        return None
    record = json.loads(pointer.read_text(encoding="utf-8"))
    path = pointer.parent / record["file"]
    if sha256(path.read_bytes()).hexdigest() != record["sha256"]:
        raise ValueError("The source checksum changed for " + source_id)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", action="append", help="A registry identifier. Defaults to all registered sources.")
    args = parser.parse_args()
    entries = registry()
    if args.source:
        entries = [entry for entry in entries if entry["id"] in args.source]
        if len(entries) != len(set(args.source)):
            parser.error("An unknown source was requested.")
    failures = []
    for entry in entries:
        try:
            path, record = download(entry)
            print(entry["id"], record["bytes"], path.name, flush=True)
        except (OSError, ValueError) as error:
            failures.append({"id": entry["id"], "error": str(error), "required": not entry.get("optional", False)})
            print(entry["id"], str(error), flush=True)
    if failures:
        ROOT.joinpath("cache").mkdir(exist_ok=True)
        ROOT.joinpath("cache", "acquisition_failures.json").write_text(json.dumps(failures, indent=2), encoding="utf-8")
    return any(failure["required"] for failure in failures)
