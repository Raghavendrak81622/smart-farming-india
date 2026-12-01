"""Regression checks for the national recommendation workflow."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sqlite3
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if (ROOT / ".deps").is_dir():
    sys.path.append(str(ROOT / ".deps"))
sys.path.insert(0, str(ROOT))

from pydantic import ValidationError
from smartfarm.app import Farm, recommend, catalogue, historical_yield, market_quote
from smartfarm.agronomy import assess, nutrient_summary, rank_crops, supported_nutrients
from smartfarm.catalog import CROPS, ACRE_TO_HA
from smartfarm.evidence import regional_environment
from smartfarm.knowledge import metadata, ecology, crop_windows
from smartfarm.plans import SavePlan, save_plan, read_plan
from smartfarm.acquisition import source_path, validate_format


BASE = dict(pin="584123", acres=4, season="Rabi", ph=6.5, n=70, p=75, k=105,
            nutrient_units={"n": "kg/ha", "p": "kg/ha", "k": "kg/ha"},
            irrigation="Rainfed", soil_type="Red")
CASES = {
    "A": BASE,
    "B": {**BASE, "season": "Kharif"},
    "C": {**BASE, "soil_type": "Black", "irrigation": "Irrigated", "ph": 7.5, "n": 150, "p": 40, "k": 200},
    "D": {**BASE, "pin": "585101"},
    "E": {**BASE, "irrigation": "Irrigated", "ph": 5.0, "n": 20, "p": 15, "k": 10},
    "F": {key: value for key, value in BASE.items() if key not in {"n", "p", "k"}},
}


def case_results():
    return {name: recommend(Farm(**data)) for name, data in CASES.items()}


class RecommendationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = case_results()

    def test_catalogue_has_all_requested_crops_and_protection(self):
        catalog = catalogue()
        self.assertEqual(len(catalog), 34)
        self.assertTrue({"wheat", "bajra", "soybean", "tomato", "mango"} <= {c["crop"] for c in catalog})
        for crop in catalog:
            with self.subTest(crop=crop["crop"]):
                self.assertTrue(crop["guide"]["source"].startswith("https://"))
                self.assertTrue(crop["watchlist"])
                self.assertTrue(crop["safety"])
                for threat in crop["watchlist"]:
                    self.assertTrue(all(threat[key] for key in ("name", "kind", "signs", "ipm", "monitoring", "source")))

    def test_all_six_cases_are_explained_and_major_conflicts_excluded(self):
        for name, plan in self.results.items():
            with self.subTest(case=name):
                self.assertLessEqual(len(plan["crops"]), 8)
                for crop in plan["crops"]:
                    self.assertNotEqual(crop["suitability"]["category"], "Low")
                    self.assertNotIn("score", crop["suitability"])
                    self.assertTrue(crop["suitability"]["soil"])
                    self.assertTrue(crop["suitability"]["season"])
                    self.assertTrue(crop["guide"]["water"])
                    for outcome in crop["suitability"]["checks"].values():
                        self.assertTrue(outcome["source"].startswith("https://"))
                        self.assertTrue(outcome["inputs"])

    def test_pins_cover_multiple_agricultural_regions(self):
        results = {}
        for pin in ("141001", "302001", "452001", "781001", "641001", "440001", "226001", "500001"):
            farm = Farm(**(BASE | {"pin": pin, "irrigation": "Irrigated", "soil_type": "Loamy"}))
            plan = recommend(farm)
            self.assertTrue(plan["crops"], pin)
            results[plan["location"]["state"]] = [c["crop"] for c in plan["crops"]]
        self.assertGreaterEqual(len(results), 7)
        self.assertGreater(len({tuple(crops) for crops in results.values()}), 2)

    def test_season_changes_recommendations(self):
        self.assertNotEqual([c["crop"] for c in self.results["A"]["crops"]],
                            [c["crop"] for c in self.results["B"]["crops"]])

    def test_missing_nutrients_remain_null(self):
        plan = self.results["F"]
        self.assertTrue(all(plan["farm"][key] is None for key in ("n", "p", "k")))
        self.assertEqual(nutrient_summary(Farm(**CASES["F"]))[0], [])
        for crop in plan["crops"]:
            self.assertTrue(all(crop["suitability"]["checks"][key]["status"] == "Unknown" for key in ("n", "p", "k")))
            self.assertNotEqual(crop["suitability"]["category"], "High")

    def test_zero_is_a_measurement_and_units_are_independent(self):
        farm = Farm(**(BASE | {"n": 0, "p": 0, "k": 0}))
        self.assertEqual(set(nutrient_summary(farm)[0]), {"n", "p", "k"})
        farm = Farm(**(BASE | {"nutrient_units": {"n": "ppm", "p": "mg/kg", "k": "kg/ha"}}))
        self.assertEqual(supported_nutrients(farm), ["k"])
        self.assertEqual(nutrient_summary(farm)[0], ["k"])

    def test_each_nutrient_influences_the_screen(self):
        normal = Farm(**(BASE | {"n": 300, "p": 20, "k": 150}))
        evidence = {"scope": "District", "source": "https://data.desagri.gov.in/", "years": [2022]}
        for key in ("n", "p", "k"):
            low = normal.model_copy(update={key: 0})
            a = assess("maize", normal, evidence, None, nutrient_summary(normal)[0])
            b = assess("maize", low, evidence, None, nutrient_summary(low)[0])
            self.assertEqual(a["checks"][key]["status"], "Supported")
            self.assertEqual(b["checks"][key]["status"], "Review")

    def test_extreme_ph_does_not_force_five_crops(self):
        plan = recommend(Farm(**(BASE | {"ph": 1})))
        self.assertEqual(plan["crops"], [])
        self.assertTrue(plan["excluded_crops"])

    def test_sandy_soil_excludes_lowland_rice_and_blackgram(self):
        plan = recommend(Farm(**(BASE | {"season": "Kharif", "soil_type": "Sandy"})))
        excluded = {c["crop"] for c in plan["excluded_crops"]}
        self.assertIn("rice", excluded)
        self.assertIn("blackgram", excluded)

    def test_rainfed_irrigated_and_partial_are_distinct(self):
        evidence = {"scope": "District", "source": "https://data.desagri.gov.in/", "years": [2022]}
        statuses = []
        for mode in ("Rainfed", "Partially irrigated", "Irrigated"):
            farm = Farm(**(BASE | {"irrigation": mode}))
            result = assess("rice", farm, evidence, 100, nutrient_summary(farm)[0])
            statuses.append(result["checks"]["water"]["status"])
        self.assertEqual(statuses, ["Conflict", "Review", "Supported"])

    def test_managed_water_packages_need_verified_access(self):
        plan = self.results["F"]
        self.assertFalse({"chilli", "tomato", "sugarcane", "potato"} & {crop["crop"] for crop in plan["crops"]})

    def test_internal_environment_changes_candidates_and_missing_is_explicit(self):
        cold = dict(temperature=-40, annual_temperature=-40, humidity=50, annual_rainfall=800)
        with patch("smartfarm.app.regional_environment", return_value=cold):
            plan = recommend(Farm(**BASE))
        self.assertEqual(plan["crops"], [])
        with patch("smartfarm.app.regional_environment", return_value=None):
            plan = recommend(Farm(**BASE))
        self.assertTrue(plan["crops"])
        self.assertTrue(all(c["suitability"]["checks"]["environment"]["status"] == "Unknown" for c in plan["crops"]))

    def test_weather_readings_are_absent_from_responses(self):
        for plan in self.results.values():
            serialized = json.dumps(plan).lower()
            for key in ('"temperature":', '"humidity":', '"rainfall":', '"annual_rainfall":', '"forecast":'):
                self.assertNotIn(key, serialized)

    def test_optional_soil_is_used_without_assuming_methods(self):
        farm = Farm(**(BASE | {"additional_soil": {"oc": {"value": .3, "unit": "%"},
                                                  "ec": {"value": 5, "unit": "dS/m"}}}))
        plan = recommend(farm)
        self.assertTrue(plan["crops"])
        for crop in plan["crops"]:
            checks = crop["suitability"]["checks"]
            self.assertEqual(checks["oc"]["status"], "Review")
            self.assertEqual(checks["ec"]["status"], "Unknown")

    def test_repeated_crop_has_a_rotation_caution(self):
        evidence = {"scope": "District", "source": "https://data.desagri.gov.in/", "years": [2022]}
        farm = Farm(**(BASE | {"previous_crop": "Bengal gram"}))
        result = assess("chickpea", farm, evidence, None, nutrient_summary(farm)[0])
        self.assertEqual(result["checks"]["rotation"]["status"], "Review")

    def test_land_size_scales_harvest_and_preserves_comparison(self):
        doubled = recommend(Farm(**(BASE | {"acres": 8})))
        for a, b in zip(self.results["A"]["crops"], doubled["crops"]):
            self.assertEqual(a["crop"], b["crop"])
            self.assertEqual(a["suitability"], b["suitability"])
            av = a["yield"]["scenarios"]["average"]["quintals"]
            bv = b["yield"]["scenarios"]["average"]["quintals"]
            if av is None:
                self.assertIsNone(bv)
            else:
                self.assertAlmostEqual(av * 2, bv)

    def test_ambiguous_products_and_perennials_have_no_invented_harvest(self):
        for crop in ("cotton", "jute", "coconut", "mustard"):
            self.assertFalse(metadata()[crop]["mass_yield_supported"])
        plan = recommend(Farm(**(BASE | {"pin": "302001", "season": "Kharif", "irrigation": "Irrigated"})))
        for crop in plan["crops"]:
            if metadata()[crop["crop"]]["perennial"] or not metadata()[crop["crop"]]["mass_yield_supported"]:
                self.assertIsNone(crop["yield"]["scenarios"]["average"]["quintals"])
                self.assertFalse(crop["price_calculation_available"])

    def test_zero_production_is_retained_and_units_are_consistent(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.row_factory = sqlite3.Row
            db.execute("CREATE TABLE yields(state,district,crop,season,year,Area,Production)")
            db.executemany("INSERT INTO yields VALUES(?,?,?,?,?,?,?)",
                           [("punjab", "ludhiana", "wheat", "rabi", year, 10, amount)
                            for year, amount in [(2019, 0), (2020, 20), (2021, 30), (2022, 40)]])
            result = historical_yield(db, "punjab", "ludhiana", "wheat", "rabi", 2 * ACRE_TO_HA)
        self.assertEqual(result["scenarios"]["conservative"]["quintals"], 0)
        self.assertAlmostEqual(result["scenarios"]["average"]["quintals"], 2.25 * 2 * ACRE_TO_HA * 10)

    def test_plan_save_and_reopen_support_eight_crop_budgets_and_nulls(self):
        plan = self.results["F"]
        budgets = {c["crop"]: {"price": 2500, "total": 40000} for c in plan["crops"]}
        request = SavePlan(id=plan["id"], budgets=budgets)
        with TemporaryDirectory() as folder, patch("smartfarm.plans.DATABASE", Path(folder) / "plans.sqlite"):
            save_plan(request)
            restored = read_plan(request.id)
        self.assertEqual(restored["farm"], plan["farm"])
        self.assertEqual(restored["crops"], plan["crops"])
        self.assertEqual(set(restored["budgets"]), set(budgets))

    def test_rank_is_deterministic(self):
        plan = self.results["A"]
        self.assertEqual([c["crop"] for c in rank_crops(plan["crops"])],
                         [c["crop"] for c in rank_crops(list(reversed(plan["crops"])))])

    def test_historical_scope_does_not_upgrade_suitability_or_break_ties(self):
        evidence = {"scope": "District", "source": "https://data.desagri.gov.in/", "years": [2022]}
        farm = Farm(**(BASE | {"pin": "141001", "season": "Rabi", "irrigation": "Irrigated", "soil_type": "Loamy"}))
        district = assess("wheat", farm, evidence, None, nutrient_summary(farm)[0], "punjab", "ludhiana")
        state_evidence = {**evidence, "scope": "State"}
        state = assess("wheat", farm, state_evidence, None, nutrient_summary(farm)[0], "punjab", "ludhiana")
        self.assertEqual(district["category"], state["category"])
        self.assertEqual(district["checks"]["regional"]["status"], state["checks"]["regional"]["status"])
        self.assertNotEqual(district["checks"]["historical"]["status"], state["checks"]["historical"]["status"])

        def ranked(scope):
            rows = []
            for crop_name in ("wheat", "chickpea"):
                crop_evidence = {**evidence, "scope": scope}
                suitability = assess(crop_name, farm, crop_evidence, None, nutrient_summary(farm)[0], "punjab", "ludhiana")
                rows.append({"crop": crop_name, "name": crop_name,
                             "suitability": suitability,
                             "yield": {"scope": scope}})
            return [item["crop"] for item in rank_crops(rows)]

        self.assertEqual(ranked("District"), ranked("State"))

    def test_download_rejects_html_disguised_as_pdf(self):
        with self.assertRaises(ValueError):
            validate_format(b"<!DOCTYPE html>blocked", {"format": "pdf"})

    def test_invalid_inputs_stay_rejected(self):
        for change in ({"n": -1}, {"ph": 15}, {"p": float("nan")}, {"season": "Winter"}, {"pin": "000000"}, {"available_water_mm": -1}):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                Farm(**(BASE | change))

    def test_independent_publications(self):
        # These publications are reserved for validation and are not rule inputs.
        cases = [
            ("141001", "Rabi", "Irrigated", "Loamy", "wheat", "validation_pau_wheat"),
            ("302001", "Kharif", "Rainfed", "Loamy", "bajra", "validation_icar_jaipur"),
            ("454001", "Kharif", "Rainfed", "Black", "soybean", "validation_icar_dhar"),
        ]
        for pin, season, water, soil, expected, reference in cases:
            with self.subTest(crop=expected):
                self.assertTrue(source_path(reference).is_file())
                farm = Farm(**(BASE | {"pin": pin, "season": season, "irrigation": water, "soil_type": soil,
                                     "ph": 6.8, "n": 300, "p": 30, "k": 180}))
                plan = recommend(farm)
                self.assertIn(expected, [crop["crop"] for crop in plan["crops"][:5]])


if __name__ == "__main__":
    unittest.main()
