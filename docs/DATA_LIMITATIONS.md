# Data limitations

- The crop catalog currently covers 34 named species, not every variety or production system in India.
- FAO EcoCrop is a global species-level reference. Its original source is discontinued and many environmental fields are missing. It does not describe current Indian cultivars or farm-specific yield response.
- Regional climate is a secondary NASA POWER-derived district aggregate. It cannot capture field elevation, irrigation source, within-district weather or forecast uncertainty. No weather reading is shown to farmers.
- Crop production records end in 2022 and usually combine varieties, farm sizes and irrigation systems. Missing years, districts or crop-season series remain unavailable. State fallback is explicitly labelled.
- Crop calendars and agricultural university packages cover selected states and systems. Publication dates, varieties and recommended systems differ. They require local KVK confirmation.
- The current curated ICAR crop-system registry covers a small number of districts. A missing district reference is an Unknown outcome, not a crop failure.
- Soil type is a farmer-selected broad class. Field depth, texture, drainage, slope, water table, sample depth and laboratory extract methods may not be known.
- NPK screening limits are broad soil-test ratings. They do not set the fertilizer dose for a crop or variety. Unknown units and missing readings remain unassessed.
- Organic-carbon status has a broad threshold. EC interpretation depends on extract method. Micronutrient critical limits depend on nutrient, extractant and region.
- The 2,200-row legacy crop recommendation dataset has no verified provenance, location, date, unit or field sampling. It is excluded from suitability rules and model fitting. No ML prediction is used.
- IPM coverage is uneven and reference material can become outdated. Pest presence is not an active outbreak. Chemical products require current registration and label verification.
- Some commodities have ambiguous harvested basis. Rice paddy versus milled basis is not assumed. Unsupported yield, market, cost, revenue and profit are withheld.
- The CACP cost benchmark is a national historical cost estimate, not a district quote or an individual farm budget.
- Pareto ranking is deterministic and transparent but has not been validated against measured farmer outcomes. Categories are screening guidance, not calibrated probabilities.
- Data counts are records and derived profiles, not counts of independent field trials.
- Kaggle, GitHub and Hugging Face discovery does not establish scientific quality or license compatibility. Only sources recorded in the registry and their documented processing are treated as integrated inputs.

For high-impact planting, fertilizer and pesticide decisions, verify the soil test and variety-specific package with the district KVK or agricultural university.
