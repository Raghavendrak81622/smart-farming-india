"""Validated transformations for the national crop catalogue and local evidence."""
from collections import defaultdict
from contextlib import closing
from io import BytesIO
import json
from math import isfinite
from pathlib import Path
import re
import sqlite3

import pandas as pd

from smartfarm.acquisition import ROOT, registry, source_path
from smartfarm.catalog import location_key

PROCESSED = ROOT / "data" / "processed"
METADATA = ROOT / "sources" / "crops.json"
MONTHS = {"Kharif": [6, 7, 8, 9, 10], "Rabi": [11, 12, 1, 2, 3], "Zaid": [3, 4, 5]}


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(".pending")
    pending.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    pending.replace(path)


def numeric(value):
    return float(value) if pd.notna(value) and isfinite(float(value)) else None


def crop_catalog():
    frame = pd.read_csv(source_path("ecocrop"), encoding="latin1")
    if frame.EcoPortCode.duplicated().any():
        raise ValueError("Duplicate EcoCrop identifiers.")
    by_code = frame.set_index("EcoPortCode")
    catalog = {}
    sources = {entry["id"]: entry for entry in registry()}
    costs = cost_benchmarks()
    for record in json.loads(METADATA.read_text(encoding="utf-8")):
        row = by_code.loc[record["ecocrop_code"]]
        if row.ScientificName != record["scientific_name"]:
            raise ValueError("Species mismatch for " + record["id"])
        ecology = {}
        for name, columns, units in (
            ("ph", ("PHMIN", "PHOPMN", "PHOPMX", "PHMAX"), "pH"),
            ("temperature", ("TMIN", "TOPMN", "TOPMX", "TMAX"), "C"),
            ("annual_precipitation", ("RMIN", "ROPMN", "ROPMX", "RMAX"), "mm/year"),
        ):
            values = [numeric(row[column]) for column in columns]
            known = [value for value in values if value is not None]
            valid = known == sorted(known)
            ecology[name] = {"absolute_min": values[0], "optimal_min": values[1],
                             "optimal_max": values[2], "absolute_max": values[3],
                             "unit": units, "valid": valid}
        ecology["texture"] = str(row.TEXT) if pd.notna(row.TEXT) else None
        ecology["absolute_texture"] = str(row.TEXTR) if pd.notna(row.TEXTR) else None
        ecology["drainage"] = str(row.DRA) if pd.notna(row.DRA) else None
        ecology["days_min"] = numeric(row.GMIN) if row.GMIN > 0 else None
        ecology["days_max"] = numeric(row.GMAX) if row.GMAX > 0 else None
        ecology["source"] = "https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=" + str(record["ecocrop_code"])
        ecology["distribution"] = sources["ecocrop"]["url"]
        ecology["scope"] = "Global species reference. Local varieties and field responses require confirmation."
        record["ecology"] = ecology
        record["nutrient_requirements"] = {
            "n": None, "p": None, "k": None, "oc": None,
            "limitation": "Crop fertilizer doses and optimal soil-test concentrations have different meanings. A local method and variety prescription is required.",
        }
        record["reference"] = sources[record["ipm_source"]]["url"]
        record["cost_benchmark"] = costs.get(record["id"])
        catalog[record["id"]] = record
    write_json(PROCESSED / "crop_catalog.json", catalog)
    return catalog


def cost_benchmarks():
    """Read only complete 2017–2024 rows from national table 2.72."""
    import pypdfium2 as pdfium
    with pdfium.PdfDocument(source_path("agricultural_statistics")) as pdf:
        page = pdf[275]
        text_page = page.get_textpage()
        text = text_page.get_text_range()
        text_page.close()
        page.close()
    if "2024-25" not in text or "Per Quintal" not in text:
        raise ValueError("The CACP cost table schema changed.")
    names = {
        "Paddy": "rice", "Jowar": "jowar", "Bajra": "bajra", "Ragi": "ragi",
        "Maize": "maize", "Arhar(Tur)": "pigeonpeas", "Moong": "mungbean", "Urad": "blackgram",
        "Cotton": "cotton", "Groundnut In Shell": "groundnut", "Sunflower Seed": "sunflower",
        "Soybean": "soybean", "Sesamum": "sesame", "Wheat": "wheat", "Barley": "barley",
        "Gram": "chickpea", "Masur (Lentil)": "lentil", "Rapeseed & Mustard": "mustard",
        "Jute": "jute", "Sugarcane": "sugarcane",
    }
    result, season = {}, "Kharif"
    for line in text.splitlines():
        if "Rabi Crops" in line:
            season = "Rabi"
        elif "Other Crops" in line:
            season = "All"
        match = re.fullmatch(r"\s*\d+\s+(.+?)\s+((?:\d+\s+){7}\d+)\s*", line)
        if match and match[1] in names:
            result[names[match[1]]] = {"rate": int(match[2].split()[-1]), "unit": "INR/quintal",
                                      "season": season, "year": "2024-25", "scope": "National A2+FL projected cost of production",
                                      "source": "https://nccd.gov.in/uploads/Agricultural_Statisitcs_at_a_Glance_2024_25_11da3cd37d.pdf#page=276"}
    if result.get("wheat", {}).get("rate") != 1182:
        raise ValueError("The CACP row alignment failed validation.")
    return result


# Source column numbers in ICAR Appendix V, verified against the column headers.
CALENDAR_COLUMNS = {
    **{page: {3: [("rice", "Kharif")], 4: [("rice", "Rabi")], 5: [("rice", "Zaid")],
              6: [("bajra", "Kharif")], 7: [("bajra", "Rabi")], 8: [("bajra", "Zaid")],
              9: [("wheat", "Rabi")]} for page in (443, 444, 445)},
    **{page: {3: [("pigeonpeas", "Kharif")], 4: [("pigeonpeas", "Kharif")],
              5: [("pigeonpeas", "Kharif")], 6: [("pigeonpeas", "Kharif")]} for page in (446, 447)},
    **{page: {3: [("mungbean", "Kharif"), ("blackgram", "Kharif")],
              4: [("mungbean", "Rabi"), ("blackgram", "Rabi")],
              5: [("mungbean", "Zaid"), ("blackgram", "Zaid")],
              7: [("chickpea", "Rabi")]} for page in (448, 449)},
    450: {3: [("soybean", "Kharif")]},
    **{page: {3: [("chickpea", "Rabi")], 4: [("lentil", "Rabi")],
              5: [("fieldpea", "Rabi")]} for page in (451, 452)},
    **{page: {3: [("groundnut", "Kharif")], 4: [("groundnut", "Rabi")],
              5: [("groundnut", "Zaid")]} for page in (453, 454)},
    **{page: {3: [("sesame", "Kharif")], 4: [("sesame", "Rabi")],
              5: [("sesame", "Rabi")], 6: [("sesame", "Zaid")]} for page in (456, 457)},
    **{page: {3: [("sunflower", "Kharif")], 4: [("sunflower", "Rabi")],
              5: [("sunflower", "Zaid")], 6: [("castor", "Kharif")],
              7: [("castor", "Rabi")], 8: [("sunflower", "Rabi")]} for page in (458, 459)},
    **{page: {3: [("cotton", "Kharif")], 4: [("maize", "Kharif")],
              5: [("maize", "Rabi")], 6: [("maize", "Zaid")]} for page in (462, 463)},
    464: {3: [("sugarcane", "Kharif")], 4: [("sugarcane", "Rabi")], 5: [("jute", "Kharif")]},
}


def joined(words):
    return " ".join(word["text"] for word in sorted(words, key=lambda word: (round(word["top"] / 3), word["x0"])))


def calendars():
    import pdfplumber
    import pypdfium2 as pdfium

    source = source_path("agricultural_statistics")
    output = []
    with pdfplumber.open(source) as raw, pdfium.PdfDocument(source) as original, pdfium.PdfDocument.new() as oriented:
        pages = sorted(CALENDAR_COLUMNS)
        oriented.import_pages(original, pages=[page - 1 for page in pages])
        for index, page_number in enumerate(pages):
            chars = raw.pages[page_number - 1].chars
            if sum(char["upright"] for char in chars) < len(chars) / 2:
                page = oriented[index]
                page.set_rotation(90)
                page.close()
        buffer = BytesIO()
        oriented.save(buffer)
    buffer.seek(0)
    states = {location_key(name) for name in pd.read_csv(ROOT / "sources" / "production.csv", usecols=["State_Name"]).State_Name.unique()}
    with pdfplumber.open(buffer) as pdf:
        for page, page_number in zip(pdf.pages, pages):
            words = page.extract_words()
            anchors = {int(word["text"][1:-1]): word["x0"] for word in words
                       if re.fullmatch(r"\([1-9]\)", word["text"]) and word["top"] < 140}
            if 2 not in anchors or 3 not in anchors:
                continue
            positions = sorted(anchors.items())
            boundaries = {}
            for index, (number, left) in enumerate(positions):
                start = (positions[index - 1][1] + left) / 2 if index else 0
                end = (left + positions[index + 1][1]) / 2 if index + 1 < len(positions) else page.width
                boundaries[number] = (start, end)
            actions = sorted([word for word in words if word["text"] in {"Sowing", "Harvesting"}], key=lambda word: word["top"])
            for index, action in enumerate(actions):
                if action["text"] != "Sowing" or index + 1 >= len(actions) or actions[index + 1]["text"] != "Harvesting":
                    continue
                harvest = actions[index + 1]
                next_top = actions[index + 2]["top"] - 2 if index + 2 < len(actions) else harvest["bottom"] + 8
                state_words = [word for word in words if word["x0"] < action["x0"] - 5 and
                               action["top"] - 2 <= word["top"] < harvest["top"] - 2]
                state = location_key(joined(state_words))
                if state not in states:
                    continue
                for column, pairs in CALENDAR_COLUMNS[page_number].items():
                    if column not in boundaries:
                        continue
                    left, right = boundaries[column]
                    column_words = [word for word in words if left <= (word["x0"] + word["x1"]) / 2 < right]
                    sowing = joined([word for word in column_words if action["top"] - 2 <= word["top"] < harvest["top"] - 2])
                    harvesting = joined([word for word in column_words if harvest["top"] - 2 <= word["top"] < next_top])
                    if not re.search(r"Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec", sowing, re.I):
                        continue
                    for crop, season in pairs:
                        output.append({"state": state, "crop": crop, "season": season,
                                       "sowing": sowing, "harvest": harvesting or None, "page": page_number,
                                       "source": "https://nccd.gov.in/uploads/Agricultural_Statisitcs_at_a_Glance_2024_25_11da3cd37d.pdf#page=" + str(page_number),
                                       "irrigation": "Unspecified in calendar"})
    # Keep distinct duration-specific windows. Do not combine them into a new variety.
    unique = {(row["state"], row["crop"], row["season"], row["sowing"], row["harvest"]): row for row in output}
    result = list(unique.values())
    write_json(PROCESSED / "crop_calendars.json", result)
    return result


def climate_profiles():
    climate = pd.read_csv(source_path("district_climate"))
    crosswalk = pd.read_csv(source_path("district_crosswalk"))
    if climate.duplicated(["district_key", "Crop_Year", "Season"]).any():
        raise ValueError("Duplicate climate district/year/season keys.")
    # Fuzzy and manual administrative matches have not been independently reviewed.
    matches = crosswalk.loc[crosswalk.match_method.eq("exact")].copy()
    matches["district_key"] = matches.stcode11.map(lambda value: f"{int(value):02d}") + "_" + matches.dtcode11.map(lambda value: f"{int(value):03d}")
    matches["state"] = matches.State_Name.map(location_key)
    matches["district"] = matches.District_Name.map(location_key)
    matches = matches.loc[~matches.duplicated(["state", "district"], keep=False)]
    frame = climate.merge(matches[["district_key", "state", "district"]], on="district_key", validate="many_to_one")
    valid = (frame.temp_mean_c.between(-60, 60) & frame.humidity_pct.between(0, 100) &
             frame.rainfall_mm.ge(0) & frame.annual_rainfall_mm.ge(0) &
             frame.centroid_lat.between(6, 39) & frame.centroid_lon.between(66, 101))
    frame = frame.loc[valid & frame.Season.isin(["Kharif", "Rabi", "Summer"])].copy()
    frame["season"] = frame.Season.replace({"Summer": "Zaid"})
    profiles = frame.groupby(["state", "district", "season"], as_index=False).agg(
        temperature=("temp_mean_c", "mean"), humidity=("humidity_pct", "mean"),
        annual_temperature=("annual_temp_mean_c", "mean"), annual_humidity=("annual_humidity_pct", "mean"),
        rainfall=("rainfall_mm", "mean"), annual_rainfall=("annual_rainfall_mm", "mean"),
        lat=("centroid_lat", "first"), lon=("centroid_lon", "first"),
        years=("Crop_Year", "nunique"), first_year=("Crop_Year", "min"), last_year=("Crop_Year", "max"),
    )
    profiles = profiles.loc[profiles.years.ge(3)]
    profiles["source"] = "https://github.com/priyanshupriyank04/india-district-crop-dataset"
    profiles.to_csv(PROCESSED / "district_climate.csv", index=False)
    return profiles


def production_records(catalog):
    source = pd.read_csv(ROOT / "sources" / "production.csv")
    names = {name: key for key, crop in catalog.items() for name in crop["production_names"]}
    selected = source.loc[source.Crop.isin(names)].copy()
    selected["crop"] = selected.Crop.map(names)
    selected["state"] = selected.State_Name.map(location_key)
    selected["district"] = selected.District_Name.map(location_key)
    selected["year"] = selected.Crop_Year
    season_names = {"Kharif": "kharif", "Rabi": "rabi", "Summer": "summer", "Whole Year": "whole year", "Winter": "winter", "Autumn": "autumn"}
    selected["season"] = selected.Season.map(season_names)
    area = pd.to_numeric(selected.Area, errors="coerce")
    valid_area = area.gt(0) & area.map(isfinite)
    selected = selected.loc[valid_area & selected.season.notna()].drop_duplicates()
    presence = selected.groupby(["state", "district", "crop", "season"], as_index=False).agg(
        first_year=("year", "min"), last_year=("year", "max"), years=("year", "nunique"),
    )
    finite_production = selected.Production.fillna(-1).map(isfinite)
    values = selected.loc[selected.Production.notna() & selected.Production.ge(0) & finite_production].copy()
    values = values.loc[values.crop.map(lambda crop: catalog[crop]["mass_yield_supported"])]
    # No common tonnes/ha ceiling. It would discard genuine high-biomass crops.
    annual = values.groupby(["state", "district", "crop", "season", "year"], as_index=False)[["Area", "Production"]].sum()
    return annual, presence


def rebuild_extended_tables(database=ROOT / "cache" / "evidence.sqlite"):
    catalog = crop_catalog()
    seasonal = calendars()
    climate = climate_profiles()
    annual, presence = production_records(catalog)
    if not database.is_file():
        raise ValueError("Run the existing preparation step first to create postal and market tables.")
    # Preserve the user's lookup file until every transformation has succeeded.
    pending = database.with_name(database.name + ".extended")
    with closing(sqlite3.connect(database)) as original, closing(sqlite3.connect(pending)) as rebuilt:
        original.backup(rebuilt)
        annual.to_sql("yields", rebuilt, if_exists="replace", index=False)
        presence.to_sql("crop_presence", rebuilt, if_exists="replace", index=False)
        climate.to_sql("district_climate", rebuilt, if_exists="replace", index=False)
        rebuilt.execute("CREATE INDEX yield_lookup ON yields(state,season,crop,district,year)")
        rebuilt.execute("CREATE INDEX presence_lookup ON crop_presence(state,district,crop,season)")
        rebuilt.execute("CREATE INDEX climate_lookup ON district_climate(state,district,season)")
        rebuilt.commit()
    pending.replace(database)
    report = {
        "catalogue_crops": len(catalog), "ecocrop_source_records": 2568,
        "district_crop_season_years": len(annual), "regional_crop_seasons": len(presence),
        "production_states": int(presence.state.nunique()), "production_districts": int(presence[["state", "district"]].drop_duplicates().shape[0]),
        "state_crop_calendar_windows": len(seasonal), "climate_profiles": len(climate),
        "climate_districts": int(climate[["state", "district"]].drop_duplicates().shape[0]),
    }
    write_json(PROCESSED / "integration_report.json", report)
    return report
