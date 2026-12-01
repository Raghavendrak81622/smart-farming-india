# Fieldwise recommendation engine audit and verification

Verified on 18 November 2026 against the local evidence cache. The existing architecture, crop catalogue, datasets, saved-plan format and soil importer were retained.

## Original pipeline and reproduced problem

1. `choose_location` in `smartfarm/app.py` resolves the PIN using the local postal directory and normalizes district/state aliases.
2. `historical_yield` selects up to five years of matching crop, season and district records. It requires three recent usable records and otherwise explicitly falls back to the same state's records. Crops without this yield evidence are omitted.
3. `seasonal_rain` in `smartfarm/climate.py` reads the local IMD-derived seasonal grid. The original agronomic water screen used it only for maize and lowland rice.
4. `nutrient_summary` identifies low available elemental N, P and K in kg/ha. Other units remain unassessed.
5. `assess` in `smartfarm/agronomy.py` assigned High, Moderate or Low from pH, nutrient, water, rotation and limited soil-type cautions.
6. `recommend` sorted by category, district evidence before state evidence, number of cautions, latest historical year and crop name. It returned the first five.

The pipeline did not use crop frequency or acreage as a popularity score. It used production records as an eligibility gate. An alphabetical tie put Black gram before Chickpea in case A. Several material checks were missing, so ties were common.

### Problems identified

- Red and black soil labels had no effect. Only sandy lowland rice and clay drainage triggered soil checks.
- Four crops shared an undocumented default preferred pH range of 6.5–7.5 and a default tolerance range of 5.0–8.5.
- Black gram and other pulses had no explicit rainfed Rabi water or residual-moisture check. The default Black gram guide described an irrigated method.
- Matching historical season labels were presented without an independent check of the local crop system or calendar.
- Organic carbon, EC and optional nutrients were stored but unused.
- Missing NPK was rejected by the API and required by the form. A browser numeric conversion would have turned a newly allowed empty string into zero.
- Rainfall totals were compared to broad crop-water minima. Effective precipitation, soil storage and critical-stage supply were unknown. A seasonal total cannot establish that a field has enough water.
- Crop-season harvest averages aggregate varieties and irrigation systems. They cannot demonstrate field-specific suitability or predict a soil-driven yield response.

## Changes and methodology

### Candidate eligibility

Keep the existing six supported crops and the same state/district/season yield selection. No record from another district is labelled as the farmer's district. State fallback remains explicit. Historical coverage can limit the candidate list. Additional species were outside this repair.

### Evidence checks

Each candidate now carries sourced outcomes for regional crop system, season, crop-specific pH, soil type, water access, N, P, K, optional supplied soil readings, rotation and historical evidence. Every outcome includes its reason, source and influencing inputs.

- Supported means the supplied information passes that particular reference screen.
- Review means a management condition or limitation needs checking.
- Unknown means an applicable value, method or local reference is unavailable.
- Conflict means a stated condition conflicts with the supported crop method or a published tolerance.

A crop is Low if any check has a Conflict, Moderate if any remaining check needs Review or is Unknown, and High when all available required checks are Supported. These are transparent screening categories. They have no field-outcome calibration. No numerical suitability score is generated.

### Ranking

First group by High, Moderate and Low. Within each group apply Pareto dominance to the agronomic checks. A crop outranks a dominated crop only when it is no worse on every check and better on at least one. Supported, Review/Unknown and Conflict have ordinal order. The algorithm adds no weighted score. Repeat on the remaining crops to obtain successive groups.

Within an equally non-dominated group, district historical evidence precedes state fallback, then crop name gives deterministic order. These remaining ties can occur between crops with different trade-offs. Frequency, cultivated area, profit and latest-year recency do not break agronomic comparisons.

### Water, soil and nutrients

- Rainfed inputs cannot establish the assured water control needed by the supported transplanted lowland rice method.
- Rainfed maize below the broad minimum water screen is flagged with a water conflict. An adequate seasonal total or missing grid still requires field-level supply review.
- Partial irrigation always needs a crop-stage budget. Irrigated inputs establish stated access while guidance still requires adequate stage-specific supply.
- Rainfed Rabi pulses need verified residual moisture. The reviewed district chickpea systems specify medium-to-deep black soil. A red-soil label does not establish those conditions.
- Black gram switches to the separately sourced rainfed guide whenever Rainfed is selected. An irrigated seed-rate or spacing example for maize is explicitly qualified.
- Sourced pH ranges replace shared defaults. Absolute limits are used only where a source states them. Departures from a preferred range produce a review. A general preferred range cannot establish a lethal threshold.
- Available elemental NPK use the existing general soil-test low-status boundaries. Each nutrient acts independently. Low N alone can pass a pulse's general screen within its preferred pH range, with an explicit starter-nutrition and effective-nodulation caveat.
- Missing and incompatible-unit readings produce Unknown. Zero remains a genuine supplied measurement.
- Organic carbon in percent is compared with the sourced general 0.5% low-status boundary.
- EC is examined but remains unclassified because the laboratory extract ratio is unavailable. Other optional nutrients remain unclassified when laboratory method and applicable critical limit are unverified. The plan explains those gaps. Values and units are retained.

The IMD input remains internal. Recommendation JSON, cultivation guides and saved snapshots contain no weather readings, weather cards or forecasts. Land size scales harvest and financial totals. It does not create a soil-suitability preference.

## Source scope

The new local reference registry covers Raichur and Kalaburagi only. The 2011 ICAR-CRIDA contingency plans document rainfed Rabi chickpea on medium-to-deep black soil and selected Kharif pigeon pea systems. Black gram and green gram entries include intercropping contexts that need separate sole-crop confirmation. Absence from this curated subset means unverified coverage. It does not establish incompatibility. [Raichur plan](https://icar-crida.res.in/CP/Karnataka/UAS,%20Raichur/KA10-Raichur%203.2.2011.pdf), [Kalaburagi/Gulbarga plan](https://www.icar-crida.res.in/CP-2012/statewiseplans/Karnataka%20(Pdf)/UAS,%20Raichur/KA8-Gulbarga%203.2.2011.pdf)

Crop-specific pH references include Kerala Agricultural University's maize guide, FAO EcoCrop pulse profiles and the cited chickpea suitability appendix. Rice uses TNAU's published acidity-reference range, with review outside that preferred range and no invented absolute cutoff. These references have different scopes and cannot validate local varieties. [Maize](https://kau.in/ml/book/maize-zea-mays), [Black gram](https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=2149), [Green gram](https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=2150), [Chickpea](https://krishikosh.egranth.ac.in/server/api/core/bitstreams/4d64814e-1265-4335-a6e5-72f6be274ba5/content), [Pigeon pea](https://www.fao.org/4/ar816e/ar816e.pdf), [Rice acidity reference](https://agritech.tnau.ac.in/pdf/3.pdf#page=23)

Water and nutrient references provide broad screening guidance. They do not supply a farm-specific irrigation budget or fertilizer dose. [FAO water needs](https://www.fao.org/4/s2022e/s2022e02.htm), [Soil testing manual](https://soilhealth.dac.gov.in/files/Manual/14072023Manual_Class_9_10.pdf), [Organic carbon ratings](https://agritech.tnau.ac.in/pdf/2.pdf#page=37), [EC constraints](https://agritech.tnau.ac.in/agriculture/agri_reosurcemgt_soil_soilcontraints.html), [Rainfed Black gram guide](https://agritech.tnau.ac.in/agriculture/CropProduction/Pulses/BlackgramRainfed.html)

## Six requested cases

All cases use 4 acres. NPK units are kg/ha when values are supplied. Case D uses PIN 585101 in Kalaburagi as the additional Karnataka district. No numerical score is reported because field-calibrated score validation is unavailable.

### Case A — PASS

PIN 584123, Raichur, Rabi, red soil, rainfed, pH 6.5, N/P/K 70.0/75.0/105.0.

Original order was Black gram (Moderate) → Chickpea (Moderate) → Green gram (Moderate) → Maize (Low) → Rice / paddy (Low).

| Rank | Crop | Category | pH | Soil type | Season | Water | N / P / K |
|---|---|---|---|---|---|---|---|
| 1 | Chickpea | Moderate | Supported | Review | Supported | Review | Supported / Supported / Review |
| 2 | Black gram | Moderate | Supported | Review | Unknown | Unknown | Supported / Supported / Review |
| 3 | Green gram | Moderate | Review | Review | Unknown | Unknown | Review / Supported / Review |
| 4 | Maize | Low | Supported | Review | Unknown | Conflict | Review / Supported / Review |
| 5 | Rice / paddy | Low | Review | Review | Unknown | Conflict | Review / Supported / Review |

District and Rabi evidence favor chickpea over unverified local Rabi pulse systems. Red soil requires a moisture/depth check. Rainfed water conflicts push the supported cereal methods behind the pulses. Low K requires nutrient planning.

**Chickpea**

- Reasons. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. The district reference dates from 2011. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. Confirm the local variety and establishment date. Soil pH fits the cited crop reference range. Low available nitrogen alone does not exclude a nodulating pulse. Confirm starter nutrition and effective inoculation locally. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. Your red soil does not establish the soil conditions in the district reference. Verify depth and retained moisture.
- Seasonal compatibility. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. Confirm the local variety and establishment date. October to November in the district rainfed reference, subject to establishment moisture.
- Water compatibility. The district rainfed chickpea system relies on conserved moisture in medium-to-deep black soil. Verify that your field has this depth and moisture reserve.
- Inputs requiring review. soil_type, district, season, irrigation, regional_climate, k.

**Black gram**

- Reasons. Soil pH fits the cited crop reference range. Low available nitrogen alone does not exclude a nodulating pulse. Confirm starter nutrition and effective inoculation locally. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. A rainfed Rabi system with adequate residual moisture has not been verified for this crop and field. Ask the local KVK before sowing.
- Inputs requiring review. pin, district, state, season, soil_type, irrigation, regional_climate, k.

**Green gram**

- Reasons. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. A rainfed Rabi system with adequate residual moisture has not been verified for this crop and field. Ask the local KVK before sowing.
- Inputs requiring review. pin, district, state, season, ph, soil_type, irrigation, regional_climate, n, k.

**Maize**

- Reasons. Soil pH fits the cited crop reference range. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. Adequate water supply is unverified for this rainfed maize system. Confirm stored root-zone water or supplemental access before planting.
- Inputs requiring review. pin, district, state, season, soil_type, irrigation, regional_climate, n, k.

**Rice / paddy**

- Reasons. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. The supported lowland method needs a level, water-retaining field. The soil label alone does not establish those conditions.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. The supported transplanted lowland rice method needs assured water control. Your rainfed input does not establish that supply.
- Inputs requiring review. pin, district, state, season, ph, soil_type, irrigation, regional_climate, n, k.

### Case B — PASS

PIN 584123, Raichur, Kharif, red soil, rainfed, pH 6.5, N/P/K 70.0/75.0/105.0.

Original order was Black gram (Moderate) → Pigeon pea (Moderate) → Green gram (Moderate) → Maize (Low) → Rice / paddy (Low).

| Rank | Crop | Category | pH | Soil type | Season | Water | N / P / K |
|---|---|---|---|---|---|---|---|
| 1 | Pigeon pea | Moderate | Supported | Supported | Supported | Review | Supported / Supported / Review |
| 2 | Black gram | Moderate | Supported | Supported | Review | Review | Supported / Supported / Review |
| 3 | Green gram | Moderate | Review | Supported | Review | Review | Review / Supported / Review |
| 4 | Maize | Low | Supported | Review | Unknown | Conflict | Review / Supported / Review |
| 5 | Rice / paddy | Low | Review | Review | Unknown | Conflict | Review / Supported / Review |

Season changes the candidate set. Pigeon pea gains a documented district Kharif system. Black gram and green gram have conditional intercropping evidence. Rainfed cereal water checks remain limiting.

**Pigeon pea**

- Reasons. Pigeon pea in black soil or red clay loam. The district reference dates from 2011. Pigeon pea in black soil or red clay loam. Confirm the local variety and establishment date. Soil pH fits the cited crop reference range. The district system includes red soil. Confirm the required depth and drainage on your field. Low available nitrogen alone does not exclude a nodulating pulse. Confirm starter nutrition and effective inoculation locally. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. The district system includes red soil. Confirm the required depth and drainage on your field.
- Seasonal compatibility. Pigeon pea in black soil or red clay loam. Confirm the local variety and establishment date. July in the district rainfed reference, subject to establishment moisture.
- Water compatibility. A rainfed system is documented, but field moisture through establishment, flowering and pod development still needs checking.
- Inputs requiring review. irrigation, season, regional_climate, k.

**Black gram**

- Reasons. Black gram with pigeon pea in black soil or red clay loam. Sole-crop management needs local confirmation. The district reference dates from 2011. Soil pH fits the cited crop reference range. The district system includes red soil. Confirm the required depth and drainage on your field. Low available nitrogen alone does not exclude a nodulating pulse. Confirm starter nutrition and effective inoculation locally. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. The district system includes red soil. Confirm the required depth and drainage on your field.
- Seasonal compatibility. Black gram with pigeon pea in black soil or red clay loam. Sole-crop management needs local confirmation. Confirm the local variety and establishment date.
- Water compatibility. A rainfed system is documented, but field moisture through establishment, flowering and pod development still needs checking.
- Inputs requiring review. season, district, state, irrigation, regional_climate, k.

**Green gram**

- Reasons. Green gram with pigeon pea in black soil or red clay loam. Sole-crop management needs local confirmation. The district reference dates from 2011. The district system includes red soil. Confirm the required depth and drainage on your field. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. The district system includes red soil. Confirm the required depth and drainage on your field.
- Seasonal compatibility. Green gram with pigeon pea in black soil or red clay loam. Sole-crop management needs local confirmation. Confirm the local variety and establishment date.
- Water compatibility. A rainfed system is documented, but field moisture through establishment, flowering and pod development still needs checking.
- Inputs requiring review. season, district, state, ph, irrigation, regional_climate, n, k.

**Maize**

- Reasons. Soil pH fits the cited crop reference range. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. Adequate water supply is unverified for this rainfed maize system. Confirm stored root-zone water or supplemental access before planting.
- Inputs requiring review. pin, district, state, season, soil_type, irrigation, regional_climate, n, k.

**Rice / paddy**

- Reasons. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. The supported lowland method needs a level, water-retaining field. The soil label alone does not establish those conditions.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. The supported transplanted lowland rice method needs assured water control. Your rainfed input does not establish that supply.
- Inputs requiring review. pin, district, state, season, ph, soil_type, irrigation, regional_climate, n, k.

### Case C — PASS

PIN 584123, Raichur, Rabi, black soil, irrigated, pH 7.5, N/P/K 150.0/40.0/200.0.

Original order was Black gram (High) → Chickpea (High) → Green gram (Moderate) → Maize (Moderate) → Rice / paddy (Moderate).

| Rank | Crop | Category | pH | Soil type | Season | Water | N / P / K |
|---|---|---|---|---|---|---|---|
| 1 | Chickpea | High | Supported | Supported | Supported | Supported | Supported / Supported / Supported |
| 2 | Black gram | Moderate | Review | Review | Unknown | Supported | Review / Supported / Supported |
| 3 | Green gram | Moderate | Review | Review | Unknown | Supported | Review / Supported / Supported |
| 4 | Maize | Moderate | Review | Review | Unknown | Supported | Review / Supported / Supported |
| 5 | Rice / paddy | Moderate | Review | Review | Unknown | Supported | Review / Supported / Supported |

Black soil matches the reviewed chickpea system. Irrigation removes its residual-moisture access limitation, while its pH and pulse nutrient screen pass. Black gram has pH and drainage cautions at 7.5.

**Chickpea**

- Reasons. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. The district reference dates from 2011. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. Confirm the local variety and establishment date. Soil pH fits the cited crop reference range. The district system includes black soil. Confirm the required depth and drainage on your field. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method. Low available nitrogen alone does not exclude a nodulating pulse. Confirm starter nutrition and effective inoculation locally. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. Available potassium passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. The district system includes black soil. Confirm the required depth and drainage on your field.
- Seasonal compatibility. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. Confirm the local variety and establishment date. October to November in the district rainfed reference, subject to establishment moisture.
- Water compatibility. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method.
- Inputs requiring review. .

**Black gram**

- Reasons. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. Available potassium passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. Check drainage in the black soil. This crop needs a drained root zone.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method.
- Inputs requiring review. pin, district, state, season, ph, soil_type, n.

**Green gram**

- Reasons. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. Available potassium passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. Check drainage in the black soil. This crop needs a drained root zone.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method.
- Inputs requiring review. pin, district, state, season, ph, soil_type, n.

**Maize**

- Reasons. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. Available potassium passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. Check drainage in the black soil. This crop needs a drained root zone.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method.
- Inputs requiring review. pin, district, state, season, ph, soil_type, n.

**Rice / paddy**

- Reasons. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. Available potassium passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. The supported lowland method needs a level, water-retaining field. The soil label alone does not establish those conditions.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method.
- Inputs requiring review. pin, district, state, season, ph, soil_type, n.

### Case D — PASS

PIN 585101, Kalaburagi, Rabi, red soil, rainfed, pH 6.5, N/P/K 70.0/75.0/105.0.

Original order was Black gram (Moderate) → Chickpea (Moderate) → Green gram (Moderate) → Maize (Low) → Rice / paddy (Low).

| Rank | Crop | Category | pH | Soil type | Season | Water | N / P / K |
|---|---|---|---|---|---|---|---|
| 1 | Chickpea | Moderate | Supported | Review | Supported | Review | Supported / Supported / Review |
| 2 | Black gram | Moderate | Supported | Review | Unknown | Unknown | Supported / Supported / Review |
| 3 | Green gram | Moderate | Review | Review | Unknown | Unknown | Review / Supported / Review |
| 4 | Maize | Low | Supported | Review | Unknown | Conflict | Review / Supported / Review |
| 5 | Rice / paddy | Low | Review | Review | Unknown | Conflict | Review / Supported / Review |

PIN resolves to Kalaburagi. The source is its own Gulbarga district plan. Similar Rabi systems and the same supplied soil/water constraints produce the same ordering as A.

**Chickpea**

- Reasons. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. The district reference dates from 2011. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. Confirm the local variety and establishment date. Soil pH fits the cited crop reference range. Low available nitrogen alone does not exclude a nodulating pulse. Confirm starter nutrition and effective inoculation locally. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. Your red soil does not establish the soil conditions in the district reference. Verify depth and retained moisture.
- Seasonal compatibility. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. Confirm the local variety and establishment date.
- Water compatibility. The district rainfed chickpea system relies on conserved moisture in medium-to-deep black soil. Verify that your field has this depth and moisture reserve.
- Inputs requiring review. soil_type, district, season, irrigation, regional_climate, k.

**Black gram**

- Reasons. Soil pH fits the cited crop reference range. Low available nitrogen alone does not exclude a nodulating pulse. Confirm starter nutrition and effective inoculation locally. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. A rainfed Rabi system with adequate residual moisture has not been verified for this crop and field. Ask the local KVK before sowing.
- Inputs requiring review. pin, district, state, season, soil_type, irrigation, regional_climate, k.

**Green gram**

- Reasons. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. A rainfed Rabi system with adequate residual moisture has not been verified for this crop and field. Ask the local KVK before sowing.
- Inputs requiring review. pin, district, state, season, ph, soil_type, irrigation, regional_climate, n, k.

**Maize**

- Reasons. Soil pH fits the cited crop reference range. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. Adequate water supply is unverified for this rainfed maize system. Confirm stored root-zone water or supplemental access before planting.
- Inputs requiring review. pin, district, state, season, soil_type, irrigation, regional_climate, n, k.

**Rice / paddy**

- Reasons. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. The supported lowland method needs a level, water-retaining field. The soil label alone does not establish those conditions.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. The supported transplanted lowland rice method needs assured water control. Your rainfed input does not establish that supply.
- Inputs requiring review. pin, district, state, season, ph, soil_type, irrigation, regional_climate, n, k.

### Case E — PASS

PIN 584123, Raichur, Rabi, red soil, irrigated, pH 5.0, N/P/K 20.0/15.0/10.0.

Original order was Black gram (Moderate) → Chickpea (Moderate) → Green gram (Moderate) → Maize (Moderate) → Rice / paddy (Moderate).

| Rank | Crop | Category | pH | Soil type | Season | Water | N / P / K |
|---|---|---|---|---|---|---|---|
| 1 | Chickpea | Moderate | Review | Review | Supported | Supported | Review / Supported / Review |
| 2 | Rice / paddy | Moderate | Supported | Review | Unknown | Supported | Review / Supported / Review |
| 3 | Black gram | Moderate | Review | Review | Unknown | Supported | Review / Supported / Review |
| 4 | Green gram | Moderate | Review | Review | Unknown | Supported | Review / Supported / Review |
| 5 | Maize | Low | Conflict | Review | Unknown | Supported | Review / Supported / Review |

Irrigation removes water-access conflicts. pH 5.0 passes the rice acidity-reference screen, creates a published-range conflict for maize, and requires review for pulses. Low nutrients remain crop-dependent constraints.

**Chickpea**

- Reasons. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. The district reference dates from 2011. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. Confirm the local variety and establishment date. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. Your red soil does not establish the soil conditions in the district reference. Verify depth and retained moisture.
- Seasonal compatibility. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. Confirm the local variety and establishment date. October to November in the district rainfed reference, subject to establishment moisture.
- Water compatibility. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method.
- Inputs requiring review. ph, soil_type, district, season, n, k.

**Rice / paddy**

- Reasons. Soil pH fits the cited crop reference range. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. The supported lowland method needs a level, water-retaining field. The soil label alone does not establish those conditions.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method.
- Inputs requiring review. pin, district, state, season, soil_type, n, k.

**Black gram**

- Reasons. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method.
- Inputs requiring review. pin, district, state, season, ph, soil_type, n, k.

**Green gram**

- Reasons. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method.
- Inputs requiring review. pin, district, state, season, ph, soil_type, n, k.

**Maize**

- Reasons. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method. Available phosphorus passes the general low-nutrient screen. This does not prescribe a fertilizer dose. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the published crop tolerance range. Get field advice before planting. Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. Irrigation is available. Confirm reliable crop-stage supply and field drainage for the selected method.
- Inputs requiring review. pin, district, state, season, ph, soil_type, n, k.

### Case F — PASS

PIN 584123, Raichur, Rabi, red soil, rainfed, pH 6.5, N/P/K missing/missing/missing.

Original order was Request rejected because N, P and K were required.

| Rank | Crop | Category | pH | Soil type | Season | Water | N / P / K |
|---|---|---|---|---|---|---|---|
| 1 | Chickpea | Moderate | Supported | Review | Supported | Review | Unknown / Unknown / Unknown |
| 2 | Black gram | Moderate | Supported | Review | Unknown | Unknown | Unknown / Unknown / Unknown |
| 3 | Green gram | Moderate | Review | Review | Unknown | Unknown | Unknown / Unknown / Unknown |
| 4 | Maize | Low | Supported | Review | Unknown | Conflict | Unknown / Unknown / Unknown |
| 5 | Rice / paddy | Low | Review | Review | Unknown | Conflict | Unknown / Unknown / Unknown |

Missing N, P and K are preserved as null and all three nutrient checks become Unknown. Eligibility and order stay the same as A under these remaining constraints. No deficiency is inferred from missing data.

**Chickpea**

- Reasons. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. The district reference dates from 2011. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. Confirm the local variety and establishment date. Soil pH fits the cited crop reference range. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. Your red soil does not establish the soil conditions in the district reference. Verify depth and retained moisture.
- Seasonal compatibility. Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture. Confirm the local variety and establishment date. October to November in the district rainfed reference, subject to establishment moisture.
- Water compatibility. The district rainfed chickpea system relies on conserved moisture in medium-to-deep black soil. Verify that your field has this depth and moisture reserve.
- Inputs requiring review. soil_type, district, season, irrigation, regional_climate, n, nutrient_units, p, k.

**Black gram**

- Reasons. Soil pH fits the cited crop reference range. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. A rainfed Rabi system with adequate residual moisture has not been verified for this crop and field. Ask the local KVK before sowing.
- Inputs requiring review. pin, district, state, season, soil_type, irrigation, regional_climate, n, nutrient_units, p, k.

**Green gram**

- Reasons. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. A rainfed Rabi system with adequate residual moisture has not been verified for this crop and field. Ask the local KVK before sowing.
- Inputs requiring review. pin, district, state, season, ph, soil_type, irrigation, regional_climate, n, nutrient_units, p, k.

**Maize**

- Reasons. Soil pH fits the cited crop reference range. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH fits the cited crop reference range. Red soil can vary from shallow sand to deeper clay loam. Confirm moisture retention and drainage for this crop.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. Adequate water supply is unverified for this rainfed maize system. Confirm stored root-zone water or supplemental access before planting.
- Inputs requiring review. pin, district, state, season, soil_type, irrigation, regional_climate, n, nutrient_units, p, k.

**Rice / paddy**

- Reasons. No repeat of this crop was reported. Verify the field rotation history. District selected-season production supports regional growing evidence. It does not establish this field's suitability.
- Soil compatibility. Soil pH is outside the preferred reference range. Review a local variety and soil management plan. The supported lowland method needs a level, water-retaining field. The soil label alone does not establish those conditions.
- Seasonal compatibility. Selected-season production records exist, but a matching local variety and sowing calendar need confirmation.
- Water compatibility. The supported transplanted lowland rice method needs assured water control. Your rainfed input does not establish that supply.
- Inputs requiring review. pin, district, state, season, ph, soil_type, irrigation, regional_climate, n, nutrient_units, p, k.

## Verification and remaining limits

The automated suite in `tests/test_recommendations.py` passes 17 tests covering the six cases, independent N/P/K changes, incompatible units, null nutrients, optional soil data, rainfed/partial/irrigated access, missing and contrasting internal climate inputs, crop-specific pH, soil conflicts, rotation aliases, deterministic dominance, state fallback, acreage scaling, invalid inputs, and isolated save/reopen persistence.

Run `python -m unittest discover -s tests -v` in the project's Python environment. The current Windows bundled runtime uses the same local dependency setup as the startup script.

All six cases also passed through the running HTTP endpoint with valid JSON and the expected checks/order. The browser submitted case F with blank NPK and displayed Unavailable for each nutrient. The supplied 12-reading soil PDF and six-crop catalogue passed API regression checks.

Case B changes the leading crop and seasonal candidate set. Case C raises chickpea to High, while the order matches A. Case E changes the order and pH outcomes. D shares A's order because the two reviewed district systems have similar constraints. F retains the order with explicitly incomplete nutrient evidence.

- These tests validate implementation behavior and data handling. Field-outcome accuracy and category calibration are unverified.
- The catalogue has six crops. Important district crops such as sorghum, sunflower and safflower remain outside it.
- Reviewed local crop-system coverage currently covers two districts. Elsewhere local agronomy is explicitly unknown. Production records alone cannot establish a matching variety, irrigation regime or sowing method.
- Contingency sources date from 2011. Confirm current varieties and advice with the local KVK.
- The yield cache ends in 2022. The seasonal grid is coarse and contains historical rainfall only. Critical-stage supply, effective precipitation, stored moisture, temperature, humidity and local extremes are unavailable for full crop-climate validation.
- Soil labels do not resolve depth, texture, drainage or field moisture. EC extract methods and optional nutrient critical-limit applicability are unavailable in the current input. Those readings receive explicit review messages.
- Yield remains the existing regional crop-season historical baseline, with mixed varieties and irrigation regimes. The repair changes suitability and guidance. It adds an explicit harvest-baseline limitation and does not infer a soil-specific yield multiplier.
- District/state averages and alphabetical ties can still produce repeated crops where supported comparisons are equal or incomparable. Random variation is absent.

## Responsible code

- `smartfarm/app.py` owns nullable NPK validation, PIN resolution, exact historical selection, assessment integration and ranking.
- `smartfarm/agronomy.py` owns pH references, independent nutrient and optional-soil checks, water/soil/season/rotation assessment, conditional guides and Pareto ranking.
- `smartfarm/regional.py` contains the reviewed district-specific source registry.
- `web/assets/app.js` preserves empty NPK as null, requests units for supplied values and displays the source/harvest limitations through the existing components.
- `web/index.html` permits unavailable NPK readings to remain blank. Navigation and visual layout are retained.
