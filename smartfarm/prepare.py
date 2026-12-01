"""Rebuild farm evidence and report retrospective validation."""
from contextlib import closing
from pathlib import Path
import json
import sqlite3
import zipfile

import numpy as np
import pandas as pd

from smartfarm.acquisition import source_path
from smartfarm.catalog import CROPS, location_key
from smartfarm.climate import prepare_climate

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "cache"
SOURCES = ROOT / "sources"
CORE = ["ph", "temperature", "humidity"]
NUTRIENTS = ["n", "p", "k"]
RECOMMENDATION_SOURCES = ("ecocrop", "district_climate", "district_crosswalk", "agricultural_statistics")


def prepare():
    missing_files = [f"sources/{name}" for name in ("pins.csv", "production.csv") if not (SOURCES / name).is_file()]
    if missing_files:
        raise FileNotFoundError("Missing required source files: " + ", ".join(missing_files) + ". See README.md.")
    missing_sources = [name for name in RECOMMENDATION_SOURCES if source_path(name) is None]
    if missing_sources:
        raise FileNotFoundError("Download the required evidence sources in README.md: " + ", ".join(missing_sources))

    WORK.mkdir(exist_ok=True)
    temp = WORK / "lookup.building"
    temp.unlink(missing_ok=True)
    pins = pd.read_csv(SOURCES / "pins.csv", dtype=str,
                       usecols=["Pincode", "OfficeName", "StateName", "District", "Latitude", "Longitude"])
    pins = pins.dropna(subset=["Pincode", "StateName", "District"]).copy()
    test_office = pins.OfficeName.str.strip().str.casefold().eq("test office").fillna(False)
    pins = pins.loc[pins.Pincode.str.fullmatch("[1-9][0-9]{5}") & ~test_office]
    for key, bounds in (("Latitude", (6, 39)), ("Longitude", (66, 101))):
        values = pd.to_numeric(pins[key], errors="coerce")
        pins[key] = values.where(values.between(*bounds))
    pins[["StateName", "District"]] = pins[["StateName", "District"]].apply(lambda column: column.str.strip().str.title())
    points = pins.groupby(["Pincode", "StateName", "District"], as_index=False).agg(
        lat=("Latitude", "median"), lon=("Longitude", "median"), offices=("Pincode", "size")
    )
    points.columns = ["pin", "state", "district", "lat", "lon", "offices"]

    apy = pd.read_csv(SOURCES / "production.csv")
    ids = {value[1]: key for key, value in CROPS.items()}
    apy = apy.loc[apy.Crop.isin(ids) & apy.Season.isin(["Kharif", "Rabi", "Summer"]) &
                  apy.Area.gt(0) & apy.Production.gt(0)].drop_duplicates().copy()
    apy["crop"] = apy.Crop.map(ids)
    apy["state"] = apy.State_Name.map(location_key)
    apy["district"] = apy.District_Name.map(location_key)
    apy["season"] = apy.Season.str.lower()
    apy["year"] = apy.Crop_Year
    apy = apy.loc[(apy.Production / apy.Area).between(.01, 20)]
    annual = apy.groupby(["state", "district", "crop", "season", "year"], as_index=False)[["Area", "Production"]].sum()

    allowed = {name.casefold(): code for code, (_, _, names, _, _) in CROPS.items() for name in names}
    def prices(frame, date_format):
        frame.columns = frame.columns.str.replace("_x0020_", "_", regex=False)
        frame["crop"] = frame.Commodity.str.strip().str.casefold().map(allowed)
        frame = frame.dropna(subset=["crop", "State", "District", "Market", "Variety", "Grade"]).copy()
        frame["date"] = pd.to_datetime(frame.Arrival_Date, errors="coerce", format=date_format).dt.strftime("%Y-%m-%d")
        frame["price"] = pd.to_numeric(frame.Modal_Price, errors="coerce")
        frame["state"] = frame.State.map(location_key)
        frame["district"] = frame.District.map(location_key)
        return frame.loc[frame.price.between(0.01, 1e6) & frame.date.notna(),
                         ["crop", "state", "district", "Market", "Commodity", "Variety", "Grade", "date", "price"]]

    bulletin = ROOT / "9ef84268-d588-465a-a308-a864a43d0070.csv"
    market_archive = ROOT / "archive (1).zip"
    batches = []
    if bulletin.is_file():
        batches.append(prices(pd.read_csv(bulletin), "%d/%m/%Y"))
    if market_archive.is_file():
        with zipfile.ZipFile(market_archive) as archive, archive.open("csv/2026.csv") as recent:
            batches.extend(prices(chunk, "%Y-%m-%d") for chunk in pd.read_csv(recent, chunksize=100_000))
    if batches:
        quotes = pd.concat(batches, ignore_index=True).drop_duplicates()
    else:
        quotes = pd.DataFrame(columns=["crop", "state", "district", "Market", "Commodity", "Variety", "Grade", "date", "price"])
    quotes["unit"] = None
    quotes["source"] = None
    verified = SOURCES / "verified_prices.csv"
    if verified.is_file():
        reported = pd.read_csv(verified)
        required = {"State", "District", "Market", "Commodity", "Variety", "Grade", "Arrival_Date", "Modal_Price",
                    "unit", "source"}
        if not required.issubset(reported.columns):
            raise ValueError("The verified price file is missing required columns. See README.md.")
        provenance = reported.source.fillna("").str.fullmatch(
            r"https://(?:[a-z0-9-]+\.)*gov\.in/\S*", case=False)
        reported = reported.loc[provenance & reported.unit.eq("INR/quintal")].copy()
        confirmed = prices(reported, "%Y-%m-%d")
        confirmed = confirmed.assign(unit=reported.loc[confirmed.index, "unit"],
                                     source=reported.loc[confirmed.index, "source"])
        quotes = pd.concat([quotes, confirmed], ignore_index=True).drop_duplicates()

    with closing(sqlite3.connect(temp)) as db, db:
        points.to_sql("pins", db, index=False)
        annual.to_sql("yields", db, index=False)
        quotes.to_sql("quotes", db, index=False)
        db.execute("CREATE INDEX pins_lookup ON pins(pin)")
        db.execute("CREATE INDEX yield_lookup ON yields(state,season,crop,district,year)")
        db.execute("CREATE INDEX quotes_lookup ON quotes(crop,state,district,date)")
    from smartfarm.data_pipeline import rebuild_extended_tables
    integration = rebuild_extended_tables(database=temp)
    temp.replace(WORK / "evidence.sqlite")
    prepare_climate(ROOT, WORK)
    scores, holdout_size = {}, 0
    if (ROOT / "Crop_recommendation.csv").is_file():
        try:
            scores, holdout_size = validate_legacy_classifiers()
        except ImportError as error:
            print(f"Optional legacy model audit skipped: {error}")

    holdout_errors = []
    for _, series in annual.groupby(["state", "district", "crop", "season"]):
        values = series.sort_values("year")
        recent = values.iloc[-6:]
        rates = (recent.Production / recent.Area).to_numpy()
        if len(rates) >= 4 and recent.year.iloc[-1] >= 2018:
            holdout_errors.append(abs(float(np.mean(rates[:-1])) - rates[-1]))
    audit = {
        "postal_candidates": len(points), "district_crop_season_years": len(annual), "price_rows": len(quotes),
        "legacy_classifier_source_holdout_rows": holdout_size, "legacy_source_holdout_accuracy": scores,
        "yield_latest_year_holdout_groups": len(holdout_errors),
        "yield_latest_year_holdout_mae_t_per_ha": float(np.mean(holdout_errors)) if holdout_errors else None,
    }
    (WORK / "validation.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))
    print(json.dumps(integration, indent=2))


def validate_legacy_classifiers():
    import joblib
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import accuracy_score
    from sklearn.model_selection import train_test_split

    data = pd.read_csv(ROOT / "Crop_recommendation.csv")
    data.columns = data.columns.str.lower()
    data = data.loc[data.label.isin(CROPS)].copy()
    train, test = train_test_split(data, test_size=.2, random_state=112, stratify=data.label)
    models, scores = {}, {}
    for mode, columns in (("weather", CORE), ("native", CORE + NUTRIENTS), ("soil", ["ph"]),
                          ("soil_native", ["ph"] + NUTRIENTS)):
        model = RandomForestClassifier(n_estimators=140, min_samples_leaf=4, random_state=112, n_jobs=2)
        model.fit(train[columns], train.label)
        scores[mode] = accuracy_score(test.label, model.predict(test[columns]))
        models[mode] = {"model": model, "fields": columns}
    joblib.dump(models, WORK / "crops.joblib", compress=3)
    return scores, len(test)
