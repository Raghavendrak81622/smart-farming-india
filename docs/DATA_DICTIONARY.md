# Processed data dictionary

## Crop catalog

`data/processed/crop_catalog.json` has one record per supported species.

| Field | Meaning |
|---|---|
| `id`, `name`, `scientific_name`, `category` | Stable internal ID, common name, scientific name and crop group. |
| `ecocrop_code` | Matched FAO EcoCrop species identifier. The species name is checked during catalog building. |
| `production_names`, `market_names` | Source commodity mappings for the existing yield and market pipelines. A match does not assert variety equivalence. |
| `ecology.ph` | Absolute and preferred species pH ranges, pH units, validity and source. Missing endpoints remain null. |
| `ecology.temperature` | Minimum, preferred minimum/maximum and maximum species temperature in °C, validity and source. |
| `ecology.annual_precipitation` | Absolute and preferred species precipitation in mm/year. It describes an annual species envelope, not effective in-season rainfall. |
| `ecology.texture`, `absolute_texture`, `drainage` | EcoCrop free-text soil descriptors. These are retained as sourced terms and not converted into unsupported soil categories. |
| `ecology.days_min`, `days_max` | EcoCrop species-cycle days where available. These are not variety-specific harvest dates. |
| `ecology.source`, `scope`, `distribution` | Species and dataset provenance and interpretation scope. |
| `nutrient_requirements` | Explicitly null NPK and organic-carbon optimum requirements unless a compatible local prescription exists. |
| `ipm_source`, `reference` | Crop protection reference registry identifier and source link. Coverage varies. |
| `harvest_basis`, `mass_yield_supported`, `financial_basis_supported` | Evidence guardrails for market matching, yield display and finance calculations. Ambiguous commodity or mass basis disables unsupported calculations. |
| `cost_benchmark` | Validated crop/season national historical cost benchmark where available. Null means unavailable. |

## Historical production

The existing `cache/evidence.sqlite` table `yields` stores `state`, `district`, `crop`, `season`, `year`, `Area` and `Production`. Source area and production units are inherited from the APY source. Implausible yield ratios, zero area, missing production and unsupported crop labels are excluded during preparation. Historical yield uses matching crop, season, year and geography. If district history does not meet recency and sample requirements, an explicit same-state fallback is attempted. Another district is never substituted as district evidence.

## Regional climate

`data/processed/district_climate.csv` contains normalized district, year and season with the processed rainfall, temperature, humidity and source-profile fields recorded by `smartfarm/data_pipeline.py`. Climate is an internal regional screening input. It is aggregated spatially and is not a farm forecast.

## Crop calendars

`data/processed/crop_calendars.json` records state, crop, season, published sowing window, source and source-specific qualifiers. Calendar entries are evidence for a published window. Missing state/crop combinations remain absent.

## District crosswalk

`data/raw/district_crosswalk` retains the source district correspondence file and checksum. `data/processed/district_climate.csv` uses the normalized mapping. A nonmatching district remains without climate data.

## Soil report inputs

NPK readings have an independently stored value and unit. Nutrient screens use only known eligible elemental values in kg/ha. Missing values serialize as null and are not interpreted as zero. Optional measurements retain their value, unit and reported method limitations. Percent organic carbon uses the documented broad low-status boundary. EC and micronutrients with unknown extract methods are explicitly unassessed.

## Finance

Historical harvest scenarios retain scope, years, source and commodity basis. Revenue requires a matching verified INR/quintal price. Cost calculations require a crop/season benchmark or farmer-provided expenses. Incomplete basis or prices produce insufficient-data results.
