"""Inspect originals and extract local reference text without modifying sources."""
from datetime import datetime, timezone
from html.parser import HTMLParser
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas as pd
if (ROOT / ".deps").is_dir():
    sys.path.append(str(ROOT / ".deps"))
from smartfarm.acquisition import registry, source_path, validate_format


class DocumentText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden += 1
        if tag in {"p", "br", "div", "tr", "li", "h1", "h2", "h3", "h4"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = max(0, self.hidden - 1)
        if tag in {"td", "th"}:
            self.parts.append(" | ")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def tabular_audit(path, encoding="utf-8"):
    frame = pd.read_csv(path, encoding=encoding, low_memory=False)
    return {
        "rows": len(frame), "columns": frame.columns.tolist(),
        "missing": frame.isna().sum().astype(int).to_dict(),
        "duplicates": int(frame.duplicated().sum()),
    }


def main():
    target = ROOT / "data" / "processed" / "references"
    target.mkdir(parents=True, exist_ok=True)
    report = {"inspected_at": datetime.now(timezone.utc).isoformat(), "sources": {}}
    for entry in registry():
        path = source_path(entry["id"])
        result = {**entry, "downloaded": path is not None}
        if path is not None:
            result["bytes"] = path.stat().st_size
            try:
                validate_format(path.read_bytes(), entry)
                result["format_valid"] = True
            except ValueError as error:
                result["format_valid"] = False
                result["error"] = str(error)
                report["sources"][entry["id"]] = result
                print("Quarantined", entry["id"], str(error), flush=True)
                continue
            if entry["format"] == "csv":
                result.update(tabular_audit(path, "latin1" if entry["id"] == "ecocrop" else "utf-8"))
            elif entry["format"] == "pdf":
                import pypdfium2 as pdfium
                output = target / (entry["id"] + ".json")
                if output.is_file():
                    pages = json.loads(output.read_text(encoding="utf-8"))
                else:
                    pages = []
                    with pdfium.PdfDocument(path) as pdf:
                        for page_number in range(len(pdf)):
                            page = pdf[page_number]
                            text_page = page.get_textpage()
                            try:
                                pages.append(text_page.get_text_range())
                            finally:
                                text_page.close()
                                page.close()
                    output.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
                result["pages"] = len(pages)
                result["pages_without_text"] = sum(not page.strip() for page in pages)
            elif entry["format"] == "html":
                parser = DocumentText()
                parser.feed(path.read_text(encoding="utf-8", errors="replace"))
                (target / (entry["id"] + ".txt")).write_text("".join(parser.parts), encoding="utf-8")
        report["sources"][entry["id"]] = result
        print("Inspected", entry["id"], flush=True)
    for name in ("sources/production.csv", "sources/pins.csv", "Crop_recommendation.csv"):
        path = ROOT / name
        if path.is_file():
            report["sources"][name] = tabular_audit(path)
    original = pd.read_csv(ROOT / "Crop_recommendation.csv")
    report["legacy_recommendation_csv"] = {
        "class_counts": original.label.value_counts().astype(int).to_dict(),
        "field_observation_provenance": "Unverified. Missing observation locations, dates, sampling methods, units and augmentation procedure.",
        "decision": "Excluded from field suitability and fertilizer thresholds. Balanced class counts do not prove synthetic generation.",
    }
    out = ROOT / "data" / "processed" / "dataset_audit.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
