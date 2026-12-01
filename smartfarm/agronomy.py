"""Sourced cultivation references and conservative field screening rules."""
from smartfarm.catalog import COST_SOURCE, CROPS
from smartfarm.regional import regional_system
from smartfarm.knowledge import ecology, generic_guide, metadata, crop_windows, readable_window, practices

SOIL_REFERENCE = "https://soilhealth.dac.gov.in/files/Manual/14072023Manual_Class_9_10.pdf"
WATER_REFERENCE = "https://www.fao.org/4/s2022e/s2022e02.htm"
TNAU = "https://agritech.tnau.ac.in/"
GUIDES = {
    "rice": {
        "duration": "105–135 days in the cited variety examples",
        "water": "High. Reliable water control for transplanted lowland systems.",
        "water_floor": 450,
        "soil": "A level field with water control is important for the transplanted lowland method.",
        "land": "Level the field, prepare the nursery near the water source, and puddle according to the local transplanting system.",
        "seed": "About 12 kg/acre for the cited long-duration nursery seed rate of 30 kg/ha. Short-duration types use a different rate.",
        "sow": "Transplant seedlings from a nursery. The guide varies hill spacing with variety and soil fertility.",
        "irrigation": "Coordinate water depth with establishment and crop stage. Confirm the field drainage and water schedule locally.",
        "harvest": "Cut once the selected variety has matured and grain is firm. Check moisture before storage.",
        "source": TNAU + "expert_system/paddy/riceecosystem.html",
    },
    "maize": {
        "duration": "About 100–140 days, depending on variety and growing system",
        "water": "Medium to high. Protect crop moisture around tasselling and silking.",
        "water_floor": 500,
        "soil": "Use a well-drained seedbed. Avoid standing water.",
        "land": "Prepare a drained seedbed. Choose ridges, furrows or beds that suit the field and irrigation method.",
        "seed": "About 8.1 kg/acre for the cited irrigated grain hybrids at 20 kg/ha.",
        "sow": "The cited irrigated example uses 60 cm rows, with 25 cm between plants.",
        "irrigation": "Check soil moisture at establishment, tasselling and silking. Adjust intervals to the field and variety.",
        "harvest": "For grain maize, wait until kernels harden and the husks dry. Confirm harvest moisture for storage.",
        "source": TNAU + "CropProduction/Millets/millets_maize.html",
    },
    "chickpea": {
        "duration": "About 85 days for the cited CO varieties",
        "water": "Avoid standing water. If irrigating, check moisture around flowering and pod formation.",
        "soil": "Well-drained soil is important. The reference chickpea pH range is 6.0–7.5, with caution above it.",
        "land": "Prepare a fine, well-drained seedbed. Rotate away from chickpea where wilt is recurring.",
        "seed": "About 30 kg/acre for CO 4 at 75 kg/ha. Confirm the rate for your variety and seed size.",
        "sow": "Line sow. The production guide lists spacing by variety and establishment method.",
        "irrigation": "Where irrigation is available, schedule from field moisture and avoid waterlogging.",
        "harvest": "Harvest when most pods have matured and dried and dry the grain for storage.",
        "source": TNAU + "agriculture/pulses_bengalgram.html",
        "soil_source": "https://krishikosh.egranth.ac.in/server/api/core/bitstreams/4d64814e-1265-4335-a6e5-72f6be274ba5/content",
    },
    "pigeonpeas": {
        "duration": "Variety dependent. Short-, medium- and long-duration types are available.",
        "water": "Dryland varieties are available. Check moisture at flowering and pod development.",
        "soil": "Use a drained field. Tamil Nadu dryland examples include red and lateritic soils.",
        "land": "Prepare a drained seedbed and choose a system suited to sole cropping or intercropping.",
        "seed": "Use the variety- and system-specific seed rate in the local package. Sole crops and intercrops differ.",
        "sow": "Dryland examples use 45 cm row spacing for short or medium types and 90 cm for some long types.",
        "irrigation": "Check soil moisture at bud formation, flowering and pod development before supplemental irrigation.",
        "harvest": "Start when most pods have matured. Confirm the variety-specific harvest stage locally.",
        "source": TNAU + "agriculture/pulses_redgram.html",
    },
    "mungbean": {
        "duration": "70–75 days for the cited rice-fallow variety",
        "water": "Avoid pooling. Check soil moisture at flowering and pod formation.",
        "soil": "Well-drained soil is preferred. FAO lists an optimal pH of 5.5–6.2.",
        "land": "Prepare a well-drained seedbed or follow the separate rice-fallow package where applicable.",
        "seed": "About 8.1 kg/acre in the cited sole-crop example at 20 kg/ha. Rice-fallow rates differ.",
        "sow": "Follow the local sole-crop spacing or the separate relay seeding method for a rice fallow.",
        "irrigation": "Check establishment moisture and protect flowering and pod formation without leaving standing water.",
        "harvest": "Check that most pods have turned dark and the seeds are hard before picking.",
        "source": TNAU + "agriculture/pulses_greengram.html",
        "soil_source": "https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=2150",
    },
    "blackgram": {
        "duration": "60–75 days among the cited varieties",
        "water": "Drained beds. Irrigate according to field moisture and avoid standing water.",
        "soil": "The cited irrigated package prefers well-drained soil.",
        "land": "Prepare fine tilth and level the field. Make beds and channels where irrigation is used.",
        "seed": "About 8.1 kg/acre in the cited irrigated example at 20 kg/ha.",
        "sow": "Use local row spacing and seed rate for the selected irrigated, dryland or relay system.",
        "irrigation": "The irrigated reference checks moisture every 7–10 days. Confirm the interval for your field.",
        "harvest": "Harvest around physiological maturity, when most pods are mature, to limit shattering losses.",
        "source": TNAU + "agriculture/CropProduction/Pulses/BlackgramIrrigated.html",
    },
}

for _crop in metadata():
    if _crop not in GUIDES:
        GUIDES[_crop] = generic_guide(_crop)

SEASONS = {"Kharif": "kharif", "Rabi": "rabi", "Zaid": "summer"}
# Government Soil Sampling & Testing Manual classes for available elemental nutrients.
NUTRIENT_LIMITS = {"n": 280, "p": 10, "k": 120}
NAMES = {"n": "nitrogen", "p": "phosphorus", "k": "potassium"}
# State-level ICAR calendars in Agricultural Statistics at a Glance, Appendix V.
WINDOWS = {
    ("maharashtra", "maize", "Kharif"): ("Early July to early August", "Early October to early November", 462),
    ("maharashtra", "maize", "Rabi"): ("Mid-October to mid-December", "Early March to early May", 462),
    ("madhyapradesh", "maize", "Kharif"): ("Mid-June to early July", "Mid-September to early November", 462),
    ("uttarpradesh", "maize", "Kharif"): ("Mid-June to mid-July", "Mid-September to mid-October", 463),
    ("tamilnadu", "maize", "Kharif"): ("Early June to mid-July", "October", 463),
    ("tamilnadu", "maize", "Rabi"): ("Early September to early October", "January", 463),
    ("punjab", "chickpea", "Rabi"): ("Mid-October to mid-November", "Mid-March to mid-April", 452),
    ("uttarpradesh", "chickpea", "Rabi"): ("Mid-October to mid-November", "Mid-March to mid-April", 452),
}


# Reviewed crop-specific ranges. Absolute limits are used only where the source states them.
PH_RULES = {
    "rice": {"preferred": (4.0, 6.0), "limits": None, "source": TNAU + "pdf/3.pdf#page=23"},
    "maize": {"preferred": (6.0, 7.0), "limits": (5.5, 8.0), "source": "https://kau.in/ml/book/maize-zea-mays"},
    "chickpea": {"preferred": (6.0, 7.5), "limits": None, "source": GUIDES["chickpea"]["soil_source"]},
    "pigeonpeas": {"preferred": (5.0, 7.0), "limits": None, "source": "https://www.fao.org/4/ar816e/ar816e.pdf"},
    "mungbean": {"preferred": (5.5, 6.2), "limits": (4.3, 8.3), "source": GUIDES["mungbean"]["soil_source"]},
    "blackgram": {"preferred": (5.5, 6.5), "limits": (4.5, 7.5), "source": "https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=2149"},
    "soybean": {"preferred": (6.0, 7.5), "limits": (4.5, 8.4),
                "source": TNAU + "horticulture/horti_vegetables_soybean.html"},
}
SOIL_RATING_SOURCE = TNAU + "pdf/2.pdf#page=37"
EC_SOURCE = TNAU + "agriculture/agri_reosurcemgt_soil_soilcontraints.html"
RAINFED_BLACKGRAM = TNAU + "agriculture/CropProduction/Pulses/BlackgramRainfed.html"
PULSES = {crop for crop, record in metadata().items() if record["legume"]}
for _crop in metadata():
    _ecology = ecology(_crop)
    if (_crop not in PH_RULES or _crop == "rice") and _ecology:
        _ph = _ecology["ph"]
        PH_RULES[_crop] = {
            "preferred": (_ph["optimal_min"], _ph["optimal_max"]),
            "limits": (_ph["absolute_min"], _ph["absolute_max"]),
            "source": _ecology["source"],
        }
    elif _ecology and PH_RULES[_crop]["limits"] is None:
        _ph = _ecology["ph"]
        PH_RULES[_crop]["limits"] = (_ph["absolute_min"], _ph["absolute_max"])
        PH_RULES[_crop]["absolute_source"] = _ecology["source"]
# Ordinal rule outcomes, never probabilities or agronomic scores.
STATUS = {"Supported": 0, "Review": 1, "Unknown": 1, "Conflict": 2}


def public_guide(crop, farm=None, suitability=None):
    guide = {key: value for key, value in GUIDES[crop].items()
             if key not in {"water_floor", "ph", "ph_limit"}}
    guide["scope"] = "Source-specific cultivation example. Confirm the local variety, seed rate and field method with your KVK."
    if farm is None:
        return guide
    if crop == "blackgram" and farm.irrigation == "Rainfed":
        guide.update(
            source=RAINFED_BLACKGRAM,
            soil="The rainfed example requires moisture conservation and a drained root zone. Confirm soil depth and stored moisture.",
            land="The Tamil Nadu rainfed example uses fine tilth and moisture conservation, with broad beds in black cotton soil or compartment bunds in red soil.",
            seed="About 8.1 kg/acre from the cited Tamil Nadu rainfed example at 20 kg/ha. Confirm the local variety and season.",
            sow="The rainfed example uses seed drilling or dibbling at 25 x 10 cm. Confirm the local cropping system.",
            water="Rainfed establishment and pod development require adequate soil moisture. A suitable regional dryland or residual-moisture system needs confirmation.",
            irrigation="Use the separate rainfed package. Check stored moisture and crop-stage water access with the local KVK before sowing.",
        )
    if crop == "maize" and farm.irrigation == "Rainfed":
        guide.update(
            seed="The available seed-rate example is for irrigated hybrids. Obtain a local rainfed variety and seed rate before sowing.",
            sow="The available spacing example is for irrigated hybrids. Confirm the rainfed system and spacing locally.",
        )
    if suitability:
        water = suitability["checks"]["water"]
        guide["water"] = water["explanation"]
        guide["irrigation"] = water["explanation"] + " " + guide["irrigation"]
        if suitability.get("calendar"):
            guide["scope"] += " A state calendar is available. Confirm the district variety and field method."
    return guide


def supported_nutrients(farm):
    units = farm.nutrient_units
    if units is None:
        units = dict.fromkeys(NUTRIENT_LIMITS, "kg/ha" if farm.nutrient_unit == "kg_ha" else None)
    return [key for key in NUTRIENT_LIMITS
            if getattr(farm, key) is not None and units.get(key) == "kg/ha" and key not in farm.screening_excluded]


def nutrient_summary(farm):
    eligible = supported_nutrients(farm)
    low = [name for name in eligible if getattr(farm, name) < NUTRIENT_LIMITS[name]]
    unassessed = [NAMES[name] for name in NUTRIENT_LIMITS if name not in eligible]
    caveat = " Unassessed " + ", ".join(unassessed) + ". Confirm missing readings, units or the laboratory testing basis." if unassessed else ""
    if low:
        return low, "Review low " + ", ".join(NAMES[name] for name in low) + " with your soil lab before buying fertilizer." + caveat
    if not eligible:
        return [], "Nutrient suitability is incomplete. Available elemental measurements in kg/ha are needed. Original readings are preserved."
    return low, "The assessed nutrients pass the general low-nutrient screen." + caveat


def check(status, explanation, source, inputs):
    return {"status": status, "explanation": explanation, "source": source, "inputs": inputs}


def soil_check(crop, farm, system):
    source = GUIDES[crop]["source"]
    if farm.soil_type == "Unknown":
        return check("Unknown", "Soil type is unknown. Verify texture, depth and drainage before choosing the field method.", source, ["soil_type"])
    if crop == "rice":
        if farm.soil_type == "Sandy":
            return check("Conflict", "Sandy soil conflicts with the supported puddled lowland method unless water retention is demonstrated.", source, ["soil_type"])
        return check("Review", "The supported lowland method needs a level, water-retaining field. The soil label alone does not establish those conditions.", source, ["soil_type"])
    if crop == "blackgram" and farm.soil_type == "Sandy":
        return check("Conflict", "Light sandy soil conflicts with the cited moisture-retentive black gram package.", "https://rarstpt.org/files/rars/package%20of%20practices/Pulses.pdf", ["soil_type"])
    env = ecology(crop)
    texture = {"Sandy": "light", "Loamy": "medium", "Clay": "heavy"}.get(farm.soil_type)
    if env and texture and env["absolute_texture"] and "wide" not in env["absolute_texture"] and texture not in env["absolute_texture"]:
        return check("Conflict", "The stated soil texture falls outside the species reference. Obtain field advice before choosing this crop.", env["source"], ["soil_type"])
    if system:
        source = system["source"]
        if farm.soil_type not in system["soils"]:
            return check("Review", "Your " + farm.soil_type.lower() + " soil does not establish the soil conditions in the district reference. Verify depth and retained moisture.", source, ["soil_type", "district", "season"])
        return check("Supported", "The district system includes " + farm.soil_type.lower() + " soil. Confirm the required depth and drainage on your field.", source, ["soil_type", "district", "season"])
    if farm.soil_type in {"Black", "Clay"}:
        return check("Review", "Check drainage in the " + farm.soil_type.lower() + " soil. This crop needs a drained root zone.", source, ["soil_type"])
    if farm.soil_type == "Red":
        return check("Review", "Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.", source, ["soil_type"])
    return check("Supported", "The stated soil can be used with the cited drained-field method. Confirm field drainage.", source, ["soil_type"])


def water_check(crop, farm, system, climate_mm):
    guide = GUIDES[crop]
    inputs = ["irrigation", "season", "regional_climate"]
    minimum = metadata()[crop].get("cycle_water_min_mm")
    supplied = getattr(farm, "available_water_mm", None)
    if minimum and supplied is not None and climate_mm is not None and climate_mm + supplied < minimum:
        return check("Conflict", "The declared water reserve and supplemental supply are below the broad crop-cycle requirement. Review field water access before planting.",
                     WATER_REFERENCE, inputs + ["available_water_mm"])
    if farm.irrigation == "Irrigated":
        return check("Supported", "Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method.", guide["source"], inputs)
    if farm.irrigation == "Partially irrigated":
        return check("Review", "Partial irrigation needs a crop-stage water budget. Verify establishment and reproductive-stage supply before sowing.", guide["source"], inputs)
    package = practices(crop)
    if package and package["water_regime"] == "assured" and not supplied:
        return check("Conflict", "The available crop package needs managed water access. A matching rainfed system and water reserve have not been verified for your field.",
                     guide["source"], inputs + ["available_water_mm"])
    if crop == "rice":
        return check("Conflict", "The supported transplanted lowland rice method needs assured water control. Your rainfed input does not establish that supply.", guide["source"], inputs)
    if crop == "maize":
        if climate_mm is not None and climate_mm < guide["water_floor"]:
            return check("Conflict", "Adequate water supply is unverified for this rainfed maize system. Confirm stored root-zone water or supplemental access before planting.", WATER_REFERENCE, inputs)
        return check("Review", "Rainfed maize needs establishment moisture and protection at tasselling and silking. Verify field water supply before planting.", WATER_REFERENCE, inputs)
    if farm.season == "Zaid":
        return check("Unknown", "Rainfed summer establishment needs verified stored moisture or a locally documented fallow system. Neither is established by these inputs.", guide["source"], inputs)
    if farm.season == "Rabi":
        if crop == "chickpea" and system:
            return check("Review", "The district rainfed chickpea system relies on conserved moisture in medium-to-deep black soil. Verify that your field has this depth and moisture reserve.", system["source"], inputs + ["soil_type", "district"])
        return check("Unknown", "A rainfed Rabi system with adequate residual moisture has not been verified for this crop and field. Ask the local KVK before sowing.", guide["source"], inputs + ["district", "soil_type"])
    if crop in PULSES:
        return check("Review", "A rainfed system is documented, but field moisture through establishment, flowering and pod development still needs checking.", RAINFED_BLACKGRAM if crop == "blackgram" else guide["source"], inputs)
    return check("Unknown", "Rainfed establishment and continuing water access need a locally documented field system. Confirm water reserves and critical crop stages before investing.", guide["source"], inputs)


def nutrient_checks(crop, farm, low):
    eligible = supported_nutrients(farm)
    checks = {}
    for key, label in NAMES.items():
        if key not in eligible:
            checks[key] = check("Unknown", label.capitalize() + " is unassessed. Confirm the reading, units and testing basis.", SOIL_REFERENCE, [key, "nutrient_units"])
        elif key in low:
            rule = PH_RULES.get(crop)
            if key == "n" and crop in PULSES and rule and all(value is not None for value in rule["preferred"]) and rule["preferred"][0] <= farm.ph <= rule["preferred"][1]:
                checks[key] = check("Supported", "Low available nitrogen alone does not exclude a nodulating pulse. Confirm starter nutrition and effective inoculation locally.", GUIDES[crop]["source"], [key])
            else:
                checks[key] = check("Review", "Available " + label + " is below the general soil-test screening limit. Obtain a soil-test nutrient plan.", SOIL_REFERENCE, [key])
        else:
            checks[key] = check("Supported", "Available " + label + " passes the general low-nutrient screen. This does not prescribe a fertilizer dose.", SOIL_REFERENCE, [key])
    for key, reading in farm.additional_soil.items():
        if key == "oc" and reading.unit == "%":
            checks[key] = check("Review" if reading.value < .5 else "Supported",
                                "Organic carbon is below the general 0.5% low-status boundary. Plan organic-matter management with local advice." if reading.value < .5 else "Organic carbon passes the general low-status screen.",
                                SOIL_RATING_SOURCE, ["additional_soil.oc"])
        elif key == "ec":
            # Laboratory extract ratios are unknown in the form and imported reports.
            # Never compare a 1:2/1:5 reading to a saturated-paste threshold.
            checks[key] = check("Unknown", "Electrical conductivity was supplied. Confirm the laboratory extract method and a crop-specific salinity assessment before interpreting this reading.", EC_SOURCE, ["additional_soil.ec"])
        else:
            checks[key] = check("Unknown", "The " + key.upper() + " reading is preserved. Its laboratory method or a locally applicable critical limit is unverified. Obtain laboratory interpretation.", SOIL_RATING_SOURCE, ["additional_soil." + key])
    return checks


def assess(crop, farm, production, climate_mm, low, state=None, district=None, environment=None):
    guide = GUIDES[crop]
    system = regional_system(state, district, crop, farm.season)
    windows = crop_windows(state, crop, farm.season)
    checks = {}
    checks["regional"] = check(
        "Supported" if system else "Review" if windows else "Unknown",
        system["description"] + " The district reference dates from " + str(system["year"]) + "." if system else
        "The state crop calendar supports this crop and season, but a district system is not verified. Confirm the district variety and field method." if windows else
        "A crop-system package for this district and season has not been verified. Local variety and establishment advice are required.",
        system["source"] if system else windows[0]["source"] if windows else guide["source"], ["pin", "district", "state", "season"],
    )
    window = WINDOWS.get((state, crop, farm.season))
    if system:
        seasonal_status = "Review" if crop in {"blackgram", "mungbean"} else "Supported"
        seasonal_text = system["description"] + " Confirm the local variety and establishment date."
    elif windows or window or (crop == "chickpea" and farm.season == "Rabi"):
        seasonal_status, seasonal_text = "Supported", farm.season + " agrees with the cited seasonal reference. Confirm the district sowing window."
    else:
        seasonal_status, seasonal_text = "Unknown", "Selected-season production records exist, but a matching local variety and sowing calendar need confirmation."
    checks["season"] = check(seasonal_status, seasonal_text, system["source"] if system else guide["source"], ["season", "district", "state"])
    rule = PH_RULES.get(crop)
    preferred, limits = (rule["preferred"], rule["limits"]) if rule else (None, None)
    if rule is None or None in preferred:
        ph_status, ph_text = "Unknown", "A verified crop-specific pH reference is unavailable."
    elif limits and all(value is not None for value in limits) and not limits[0] <= farm.ph <= limits[1]:
        ph_status = "Conflict"
        ph_text = "Soil pH is outside the published crop tolerance range. Get field advice before planting."
    elif preferred[0] <= farm.ph <= preferred[1]:
        ph_status = "Supported"
        ph_text = "Soil pH fits the cited crop reference range."
    else:
        ph_status = "Review"
        ph_text = "Soil pH is outside the preferred reference range. Review a local variety and soil management plan."
    ph_source = rule.get("absolute_source", rule["source"]) if rule and ph_status == "Conflict" else rule["source"] if rule else guide["source"]
    checks["ph"] = check(ph_status, ph_text, ph_source, ["ph"])
    checks["soil_type"] = soil_check(crop, farm, system)
    checks["water"] = water_check(crop, farm, system, climate_mm)
    env = ecology(crop)
    if environment and env and env["temperature"]["valid"]:
        measured = environment["annual_temperature"] if metadata()[crop]["perennial"] else environment["temperature"]
        thresholds = env["temperature"]
        limits = (thresholds["absolute_min"], thresholds["absolute_max"])
        optimal = (thresholds["optimal_min"], thresholds["optimal_max"])
        status = "Review"
        explanation = "The growing environment needs a local variety and establishment check."
        if all(value is not None for value in limits) and not limits[0] <= measured <= limits[1]:
            status = "Conflict"
            explanation = "The regional growing environment falls outside the species reference. Choose a different crop or seek a protected/local adaptation assessment."
        elif all(value is not None for value in optimal) and optimal[0] <= measured <= optimal[1]:
            status = "Supported"
            explanation = "The regional growing environment passes the species reference screen. Confirm the local planting date."
        checks["environment"] = check(status, explanation, env["source"], ["pin", "district", "season", "regional_climate"])
    else:
        checks["environment"] = check("Unknown", "A matching regional growing-environment screen is unavailable. Confirm local establishment suitability.", guide["source"], ["pin", "district", "season", "regional_climate"])
    moisture_status = "Unknown"
    moisture_text = "A regional moisture assessment for this crop and production system needs local confirmation."
    if environment and env and env["annual_precipitation"]["valid"]:
        rain = env["annual_precipitation"]
        if farm.irrigation == "Irrigated":
            moisture_status = "Supported"
            moisture_text = "The stated irrigation access can support a managed water plan. Confirm actual crop-stage supply."
        elif rain["optimal_min"] is not None and rain["optimal_max"] is not None:
            if rain["optimal_min"] <= environment["annual_rainfall"] <= rain["optimal_max"]:
                moisture_status = "Supported"
                moisture_text = "The broad regional moisture context passes the species screen. Verify water reserves and access at critical crop stages."
            else:
                moisture_status = "Review"
                moisture_text = "The regional moisture context is outside the preferred species reference. Verify stored water, drainage and critical-stage access."
    checks["moisture"] = check(moisture_status, moisture_text, env["source"] if env else guide["source"], ["district", "irrigation", "regional_climate", "available_water_mm"])
    checks.update(nutrient_checks(crop, farm, low))
    aliases = {
        "rice": {"paddy"}, "maize": {"corn"}, "chickpea": {"bengalgram"},
        "pigeonpeas": {"redgram", "tur", "arhar"}, "mungbean": {"moong", "greengram"},
        "blackgram": {"urad", "urd"},
    }
    previous = "".join(char for char in farm.previous_crop.casefold() if char.isalnum())
    names = {"".join(char for char in name.casefold() if char.isalnum())
             for name in (crop, *CROPS[crop][:2])}
    repeated = previous in names | aliases.get(crop, set())
    checks["rotation"] = check(
        "Review" if repeated else "Supported",
        "The same crop was grown last time. Review rotation and disease carry-over." if repeated else
        "No repeat of this crop was reported. Verify the field rotation history.",
        guide["source"], ["previous_crop"],
    )
    checks["historical"] = check(
        "Supported" if production["scope"] == "District" else "Review",
        "District selected-season production supports regional growing evidence. It does not establish this field's suitability." if production["scope"] == "District" else
        "Only state-level production is usable. District growing evidence is limited.",
        production["source"], ["pin", "district", "state", "season"],
    )
    if metadata()[crop].get("species_limitation"):
        checks["variety"] = check("Review", metadata()[crop]["species_limitation"], guide["source"], ["district", "previous_crop"])
    else:
        checks["variety"] = check("Supported", "Confirm a locally released variety for the documented crop method.", guide["source"], ["district"])
    if metadata()[crop]["multi_year"]:
        checks["horizon"] = check("Review", "This crop can extend beyond one farming season. Confirm the establishment period, water commitment and time to first sale before investing.", guide["source"], ["season", "irrigation"])
    else:
        checks["horizon"] = check("Supported", "An annual crop system can be planned within the local crop calendar.", guide["source"], ["season"])
    outcomes = {entry["status"] for entry in checks.values()}
    level = "Low" if "Conflict" in outcomes else "Moderate" if outcomes & {"Review", "Unknown"} else "High"
    result = {
        "category": level,
        "reasons": [entry["explanation"] for entry in checks.values() if entry["status"] == "Supported"],
        "cautions": [entry["explanation"] for entry in checks.values() if entry["status"] != "Supported"],
        "soil": checks["ph"]["explanation"] + " " + checks["soil_type"]["explanation"],
        "season": seasonal_text, "checks": checks,
    }
    if system and system.get("sowing"):
        result["season"] += " " + system["sowing"]
    if windows:
        first = windows[0]
        result["calendar"] = {"sowing": readable_window(first["sowing"]), "harvest": readable_window(first["harvest"]), "source": first["source"]}
        result["season"] += " The state reference gives " + readable_window(first["sowing"]) + "."
    elif window:
        sowing, harvest, page = window
        result["calendar"] = {"sowing": sowing, "harvest": harvest, "source": f"{COST_SOURCE}#page={page}"}
    return result


def rank_crops(crops):
    """Constraint category, then Pareto dominance, then stable crop-name ordering.

    A dominates B only if no agronomic check is worse and at least one is better.
    Historical production scope does not increase suitability or break ranking ties.
    No weighted score exists.
    """
    ranked = []
    dimensions = sorted({key for crop in crops for key in crop["suitability"]["checks"] if key != "historical"})
    for category in ("High", "Moderate", "Low"):
        remaining = [crop for crop in crops if crop["suitability"]["category"] == category]
        while remaining:
            vectors = {}
            for crop in remaining:
                checks = crop["suitability"]["checks"]
                vectors[crop["crop"]] = tuple(STATUS[checks[key]["status"]] for key in dimensions)
            front = []
            for crop in remaining:
                vector = vectors[crop["crop"]]
                dominated = any(
                    all(left <= right for left, right in zip(other, vector)) and
                    any(left < right for left, right in zip(other, vector))
                    for name, other in vectors.items() if name != crop["crop"]
                )
                if not dominated:
                    front.append(crop)
            front.sort(key=lambda crop: crop["name"])
            ranked.extend(front)
            selected = {crop["crop"] for crop in front}
            remaining = [crop for crop in remaining if crop["crop"] not in selected]
    return ranked
