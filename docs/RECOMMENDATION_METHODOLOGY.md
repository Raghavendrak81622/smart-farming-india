# Recommendation methodology

The engine uses agronomic evidence rules and historical evidence. It does not load an ML classifier. The available legacy CSV has no verified location, dates, units or sampling provenance and is not suitable as field-level model training data.

1. Resolve the PIN against the local postal directory. When multiple districts apply, use the selected district. A missing PIN or location is reported.
2. Look up district crop-season production and recent yield. Use a same-state fallback only under the existing documented recency and coverage rules. Production presence is a candidate-eligibility signal; it is not evidence that a crop is agronomically suitable. Its geographic scope is reported separately and cannot upgrade suitability or break ranking ties.
3. Apply season, source-specific soil pH, stated soil-type, water-access and rotation checks.
4. Apply the species environmental screen when a validated district climate profile and EcoCrop range are both available. Unknown range endpoints remain unknown. Weather values stay internal.
5. Assess N, P and K independently only when the value and unit are supported. Null and incompatible units are unassessed. Soil Health Card general nutrient classes are screening references, not crop fertilizer prescriptions.
6. Assess optional organic carbon, EC and micronutrients only where the available unit and laboratory method support interpretation. Otherwise report the parameter as unassessed.
7. Exclude candidates with documented major conflicts. Retain Review or Unknown candidates with clear reasons where the evidence does not establish exclusion.
8. Group by High, Moderate and Low screening category. Within a group, Pareto dominance compares ordinal agronomic and evidence checks without assigning weights or numeric suitability scores. When candidates remain incomparable, stable crop-name ordering provides deterministic presentation. Historical production scope is not an agronomic ranking dimension.
9. Return fewer than five or eight crops if fewer candidates have sufficient historical harvest evidence and no major conflict. Excluded crops carry explanations.

Suitability categories summarize whether required checks pass, require review, are unknown, or conflict. They are not probabilities or validated yield forecasts. No field-outcome calibration dataset supports a numerical score.

Land area scales harvest and cost calculations. It does not alter suitability. Harvest is based on historical regional yield where sufficient records exist. A historic average is not a farm-level prediction. Market revenue is calculated only where commodity, date, market, unit and provenance align. Cost and profit require a compatible cost benchmark or farmer-entered budget.

Weather rainfall, temperature and humidity inform the backend assessment only. The farmer-facing response contains explanations of compatibility and water limitations, without weather values or forecast cards.
