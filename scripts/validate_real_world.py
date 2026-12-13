"""Run a fixed 30-profile recommendation audit and emit a reproducible report."""
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if (ROOT / ".deps").is_dir():
    sys.path.append(str(ROOT / ".deps"))

from smartfarm.app import Farm, recommend
from smartfarm.knowledge import metadata
from smartfarm.regional import regional_system
from smartfarm.catalog import location_key

PROFILES = ROOT / "tests" / "validation_profiles.json"
OUTPUT = ROOT / "docs" / "REAL_WORLD_VALIDATION.md"
INDEPENDENT = {
    "F01": ("wheat", "PAU wheat package"),
    "F02": ("bajra", "ICAR-CRIDA Jaipur package"),
    "F03": ("soybean", "ICAR-CRIDA Dhar package"),
}


def main():
    profiles = json.loads(PROFILES.read_text(encoding="utf-8"))
    report = [
        "# Fieldwise real-world recommendation validation",
        "",
        "Run date " + datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat() + ".",
        "",
        "These are plausible synthetic farm profiles for repeatable stress testing, not actual farms or independent ground truth. Top crops are model outputs. Matching independent packages were inspected where cached. An absent matching publication is unsupported, not a successful match. This evaluation reports evidence coverage and contradictions visible in the available sources. It does not calculate accuracy.",
        "",
        "## Full-profile results",
        "",
    ]
    totals = {"profiles": len(profiles), "returned": 0, "supported_matches": 0,
              "direct_disagreements": 0, "no_direct_reference": 0, "low_candidates": 0}
    for profile in profiles:
        farm_data = {key: value for key, value in profile.items()
                     if key in Farm.model_fields}
        farm = Farm(**farm_data)
        plan = recommend(farm)
        crops = plan["crops"][:5]
        totals["returned"] += len(crops)
        totals["low_candidates"] += len(plan.get("excluded_crops", []))
        report += [f"### {profile['id']} · {plan['location']['district']}, {plan['location']['state']}",
                   "",
                   f"{farm.season}, {farm.soil_type} soil, pH {farm.ph:g}, {farm.irrigation.lower()}, {farm.acres} acres. "
                   f"N/P/K " + "/".join("missing" if getattr(farm, key) is None else str(getattr(farm, key))
                                          for key in ("n", "p", "k")) + ".",
                   "", "| Rank | Crop | Suitability | District system | Season | Soil | Water | Climate | Yield basis | Market/cost |",
                   "|---:|---|---|---|---|---|---|---|---|---|"]
        for rank, crop in enumerate(crops, 1):
            checks = crop["suitability"]["checks"]
            yield_data = crop["yield"]
            quote = crop.get("market")
            record = metadata()[crop["crop"]]
            system = regional_system(location_key(plan["location"]["state"]),
                                     location_key(plan["location"]["district"]),
                                     crop["crop"], farm.season)
            if system:
                totals["supported_matches"] += 1
                reference = "Local plan available"
            elif profile["id"] in INDEPENDENT and crop["crop"] == INDEPENDENT[profile["id"]][0]:
                totals["supported_matches"] += 1
                reference = INDEPENDENT[profile["id"]][1] + " available"
            else:
                reference = "No exact local independent match"
                totals["no_direct_reference"] += 1
            if checks["water"]["status"] == "Conflict" or checks["ph"]["status"] == "Conflict" or checks["soil_type"]["status"] == "Conflict":
                totals["direct_disagreements"] += 1
                agreement = "Model conflict screen"
            else:
                agreement = "No direct contradiction established"
            quote_text = "unverified/missing" if not quote else (
                "verified" if quote.get("verified") and not quote.get("stale") else "not verified or stale")
            costs = "available" if crop.get("estimated_cost") is not None else "insufficient data"
            report.append(
                f"| {rank} | {crop['name']} | {crop['suitability']['category']} | {reference}; {agreement} | "
                f"{checks['season']['status']} | {checks['soil_type']['status']}/{checks['ph']['status']} | "
                f"{checks['water']['status']} | {checks['environment']['status']}/{checks['moisture']['status']} | "
                f"{yield_data['scope']}; {', '.join(map(str, yield_data['years'])) or 'no years'} | "
                f"{quote_text}; {costs} |")
        if not crops:
            report.append("| — | No supported crop candidates | — | — | — | — | — | — | — | — |")
        report += ["", "Excluded for a major rule conflict " +
                   (", ".join(item["name"] + " (" + "; ".join(item["reasons"]) + ")"
                              for item in plan.get("excluded_crops", [])) or "none") + ".",
                   ""]
    report += [
        "## Summary",
        "",
        f"- Profiles evaluated: {totals['profiles']}.",
        f"- Recommendations returned: {totals['returned']}.",
        f"- Top-five crop entries with a matching curated district-system package or explicit independent spot-check: {totals['supported_matches']}.",
        f"- Entries without an exact local independent publication: {totals['no_direct_reference']}.",
        f"- Candidate crops excluded for a major agronomic conflict before ranking: {totals['low_candidates']}.",
        f"- Top-five entries carrying an unresolved pH, soil or water conflict: {totals['direct_disagreements']}.",
        "",
        "These counts describe code decisions and reference coverage, not correctness or accuracy. The explicit spot checks use the [PAU Ludhiana wheat package](https://pau.edu/index.php?DO=viewEventDetail&_act=manageEvent&intID=6993), [ICAR-CRIDA Jaipur contingency plan](https://www.icar-crida.res.in/CP-2012/statewiseplans/Rajastan%20(Pdf)/RAU,%20Bikaner/RAJ1-Jaipur%203.2.2011.pdf), and [ICAR-CRIDA Dhar contingency plan](https://icar-crida.res.in/CP/madhya%20pradesh/MP22-Dhar-26.6.2012.pdf). [FAO EcoCrop](https://www.fao.org/geospatial/data-and-tools/data-portals/ecocrop/en) provides broad species-range screening, not independent local proof. Only directly matching crop, season, district and system statements count as local support. No blind, farm-level independent outcome set exists.",
        "",
        "## Dataset influence and popularity-bias check",
        "",
        "| Input/source | Effect on crop selection | Limitation |",
        "|---|---|---|",
        "| PIN directory | Selects district/state and regional climate profile | Postal district can span different soils and farming systems |",
        "| District crop-season production | Can establish crop presence and unlock candidate eligibility; separately labels district historical evidence | At least three recorded years does not establish plot suitability or popularity-adjusted probability |",
        "| State crop calendar / reviewed regional crop-system package | Can establish candidate eligibility and gives season or local-system evidence | Coverage is incomplete and sources may be old |",
        "| Farmer soil, irrigation, season and rotation inputs | Feed crop-specific rule checks and conflict exclusions | Some measurements/units and field characteristics are missing |",
        "| EcoCrop species ranges and district climate profile | Screen broad temperature/moisture compatibility when both sides of a comparison are available | Species-level, aggregate, incomplete and not variety or field validated |",
        "| Yield records | Provide a regional historical baseline and disclose scope/years | Do not predict a specific farm's yield |",
        "| Mandi quotes and CACP costs | Do not change crop suitability/rank; feed financial calculation only if the units/source/basis pass validation | Archived prices are mostly unverified; cost is a national benchmark |",
        "| Legacy 2,200-row crop recommendation CSV | No effect; excluded from recommendation/model fitting | Provenance, location and units are not established |",
        "",
        "A counterfactual regression check changed a wheat profile's production scope from district to state while holding farm inputs and crop fixed. This changes the explicit historical-evidence label, but not agronomic suitability or the regional-system check. Paired-candidate ranking likewise confirms district versus state yield scope alone cannot break ties. Production history still determines whether a crop has enough regional presence evidence to enter the candidate list; this creates availability bias against crops with sparse historical records and remains a limitation.",
        "",
        "## Yield, market and cost audit",
        "",
        "Historical production can support a regional descriptive yield baseline where the same crop, season and geography have at least three sufficiently recent observations. It cannot validate a farmer-specific yield prediction. The records mix varieties and irrigated/rainfed practices and end in 2022. Profiles above show the geographic scope and years actually returned.",
        "",
        "The quote database contains archived commodity labels, but most rows have no verified unit or source. The market matcher can display such quotes as evidence with `verified=false`, but they must not feed revenue. A price must match crop, date, district/state scope, INR/quintal and a government source. National historical CACP A2+FL cost rates are benchmarks only, not local farm costs. Profit remains unavailable when harvest basis, verified price or a compatible cost is missing.",
        "",
        "## Current limits",
        "",
        "- Crop profiles are stress tests designed by the project team. They are not sampled farmer records.",
        "- The independent references are contingency packages and extension publications, not plot-level measured outcome labels.",
        "- The 30 profiles cannot reveal performance over the full variety, sowing-date, soil-depth, drainage and irrigation combinations found on farms.",
        "- District and seasonal climate is an aggregate. It does not resolve sowing date, irrigation source, field drainage or within-district variability.",
        "- EcoCrop ranges are species-level and incomplete. Variety-level responses remain unverified.",
        "- A status labelled supported means only that an input falls within a cited screening reference. It is not proof of a successful harvest.",
        "- No accuracy, precision, recall or calibrated suitability percentage is reported.",
        "",
        "## Reproduction",
        "",
        "Run `python scripts/validate_real_world.py` from the project root. Inputs are in `tests/validation_profiles.json`. The generator uses the normal PIN lookup, crop evidence, climate and recommendation path.",
        "",
        "Independent source links are in `sources/datasets.json` and the detailed audit in `data/processed/dataset_audit.json`.",
        "",
    ]
    OUTPUT.write_text("\n".join(report), encoding="utf-8")
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
