"""Check integrated data contracts and independently reproduce sampled climate rows."""
import calendar
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas as pd
if (ROOT / ".deps").is_dir():
    sys.path.append(str(ROOT / ".deps"))
from smartfarm.acquisition import registry, source_path, validate_format
from smartfarm.knowledge import metadata, ecology
from smartfarm.catalog import location_key
from smartfarm.data_pipeline import PROCESSED, write_json


def main():
    checks = []
    for entry in registry():
        path = source_path(entry["id"])
        if path is None:
            if not entry.get("optional"):
                raise ValueError("A required source is missing " + entry["id"])
            continue
        try:
            validate_format(path.read_bytes(), entry)
        except ValueError:
            if not entry.get("optional"):
                raise
    checks.append("Source checksums and required file formats")
    catalog = metadata()
    assert len(catalog) >= 34
    for crop in catalog:
        env = ecology(crop)
        assert env is not None, crop
        assert env["ph"]["valid"] and env["temperature"]["valid"], crop
        assert env["days_min"] is None or env["days_min"] > 0, crop
    checks.append("All 34 species, ecological ranges and missing cycle values")
    seasons = json.loads((PROCESSED / "crop_calendars.json").read_text(encoding="utf-8"))
    assert any(row["state"] == "punjab" and row["crop"] == "wheat" and row["season"] == "Rabi" for row in seasons)
    assert any(row["state"] == "madhyapradesh" and row["crop"] == "soybean" and row["season"] == "Kharif" for row in seasons)
    checks.append("Calendar column alignment and verified state/crop/season samples")
    climate = pd.read_csv(source_path("district_climate"))
    for entry in registry():
        if not entry["id"].startswith("nasa_check_"):
            continue
        original = json.loads(source_path(entry["id"]).read_text())
        assert original["parameters"]["PRECTOTCORR"]["units"] == "mm/day"
        data = original["properties"]["parameter"]
        selected = climate.loc[climate.district_key.eq(entry["district_key"]) & climate.Crop_Year.eq(2010) & climate.Season.eq("Kharif")]
        assert len(selected) == 1
        row = selected.iloc[0]
        expected_temp = statistics.mean(data["T2M"][f"2010{month:02d}"] for month in range(6, 11))
        expected_humidity = statistics.mean(data["RH2M"][f"2010{month:02d}"] for month in range(6, 11))
        expected_rain = sum(data["PRECTOTCORR"][f"2010{month:02d}"] * calendar.monthrange(2010, month)[1] for month in range(6, 11))
        assert abs(row.temp_mean_c - expected_temp) < .001
        assert abs(row.humidity_pct - expected_humidity) < .001
        assert abs(row.rainfall_mm - expected_rain) < .001
        checks.append("NASA monthly reproduction for " + entry["id"].replace("nasa_check_", ""))
    profiles = pd.read_csv(PROCESSED / "district_climate.csv")
    assert not profiles.duplicated(["state", "district", "season"]).any()
    assert profiles.humidity.between(0, 100).all()
    assert profiles.years.ge(3).all()
    checks.append("Climate profile uniqueness, humidity bounds and year coverage")
    result = {"passed": len(checks), "checks": checks}
    write_json(PROCESSED / "validation_report.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
