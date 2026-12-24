# Ecological compatibility
2026-12-22 11:43 UTC

**Result: it works as a plausibility check, but does not measurably improve accuracy.** Most of the 20 species live across much of India, so place rarely separates them.

| Part | Weight | Question | Source |
|---|---|---|---|
| Place | .55 | Is it recorded near here, compared with all birds recorded here? | eBird through GBIF, doi 10.15468/aomfnb, CC BY 4.0 |
| Height | .20 | Is the height usual for it? | AWS Terrain Tiles at up to 300 eBird places per species |
| Month | .15 | Is it recorded in this month? | eBird |
| Habitat | .10 | Is this its main habitat or a similar one? | AVONET, doi 10.1111/ele.13898 |

Weights are design choices, not learned. Time of day is not scored because no reliable data was found.

| Files | Set | n | Media only | With ecology | Fixed | Broken | True species compatible | Mean score, true species | Mean score, others |
|---|---|---|---|---|---|---|---|---|---|
| Photos | cross-validation | 2050 | 90.9% | 91.0% | 4 | 2 | 99.7% | 1.00 | 0.88 |
| Photos | validation | 405 | 91.6% | 91.9% | 1 | 0 | 99.0% | 0.99 | 0.90 |
| Recordings | cross-validation | 1001 | 92.1% | 92.1% | 0 | 0 | 100.0% | 1.00 | 0.93 |
| Recordings | validation | 145 | 89.7% | 89.7% | 0 | 0 | 100.0% | 1.00 | 0.88 |

Safeguards, all tested: missing or invalid details have no effect; approximate places count half; the odds between two species change at most 4 times; a species given 90% or more by the photo or sound cannot be replaced; ecology can never produce "potentially unfamiliar". No label or project observation was used to build the reference data.

Limits: eBird effort is uneven and the grid cells are about 75 km wide. AVONET's licence was not stated where the file was downloaded, so check it before publishing `species_ecology.json`.
