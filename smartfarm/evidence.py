"""Match regional crop evidence independently of harvest availability."""
from smartfarm.catalog import YIELD_SOURCE
from smartfarm.knowledge import crop_windows, metadata


def growing_evidence(db, state, district, crop, season):
    """Require matching reported crop/season evidence or an explicit state calendar."""
    tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "crop_presence" not in tables:
        return None
    seasons = [season]
    if metadata()[crop]["category"] in {"vegetable", "fruit", "plantation"} or crop_windows(state, crop, {"kharif": "Kharif", "rabi": "Rabi", "summer": "Zaid"}[season]):
        seasons.append("whole year")
    placeholders = ",".join("?" for _ in seasons)
    sql = f"""SELECT min(first_year) AS first_year,max(last_year) AS last_year,max(years) AS years
              FROM crop_presence WHERE state=? AND crop=? AND season IN ({placeholders}) {{district_filter}}"""
    for scope, clause, suffix in (("District", "AND district=?", (district,)), ("State", "", ())):
        row = db.execute(sql.format(district_filter=clause), (state, crop, *seasons, *suffix)).fetchone()
        if row and row["years"] and row["years"] >= 3:
            return {"scope": scope, "source": YIELD_SOURCE, "years": [row["first_year"], row["last_year"]]}
    windows = crop_windows(state, crop, {"kharif": "Kharif", "rabi": "Rabi", "summer": "Zaid"}[season])
    if windows:
        return {"scope": "State calendar", "source": windows[0]["source"], "years": []}
    return None


def regional_environment(db, state, district, season):
    exists = db.execute("SELECT 1 FROM sqlite_master WHERE name='district_climate'").fetchone()
    if not exists:
        return None
    row = db.execute("SELECT * FROM district_climate WHERE state=? AND district=? AND season=?",
                     (state, district, season)).fetchone()
    return dict(row) if row else None


def missing_yield(crop, scope):
    return {
        "available": False, "scope": scope, "years": [], "source": YIELD_SOURCE,
        "basis": metadata()[crop]["harvest_basis"],
        "limitation": "Insufficient data for a harvest estimate with a verified crop, period and product unit.",
        "scenarios": {name: {"quintals_per_acre": None, "quintals": None}
                      for name in ("conservative", "average", "optimistic")},
    }
