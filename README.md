# Reproducing the THERRA fire radiative power comparison

This is a private research draft. The scientific question is reproduced verbatim below.

> For near-synchronous observations of the same THERRA fire cluster, how does the distribution of the ratio of summed fire radiative power (FRP) between satellites vary with cluster size?

The convention throughout is the sum of usable VIIRS power divided by the sum of usable geostationary power for one pair, one retained cluster and one window. The unit of the primary empirical distribution is a matched 512 s window. Each cluster contributes to a single nominal size class and may contribute to several pairs. The spread pools within-cluster changes and between-cluster differences. Both sensors in each comparison help define the footprint.

## Contents and provenance

- `manuscript.typ` contains the article and numeric appendices. Its only image inputs are `ratios.png` and `spread.png` from the saved evidence, referenced by basename.
- `issue.json` holds the question and intuition. The short question omits the parenthetical abbreviation to fit the field. The article and `notes.md` preserve the full question.
- `sources.md` records literature access, scope and product documentation. `notes.md` preserves design decisions, evidence review and open uncertainties.
- `responses.md` records the independent scientific review, evidence checks, changes and unresolved limits. The separate editorial assessment was unavailable.
- `analysis.py` is the restricted THERRA reader callback. `render.py` is the aggregate reporting stage. The latter is part of the empirical workflow and is separate from article typesetting.

The following SHA-256 values come from the saved evidence. The index hash identifies the index alone. Reproduction also requires the corresponding frozen observation partitions, the reader and their ordering.

| Item | SHA-256 |
| --- | --- |
| Index16 | `619a1abacb7c8b0b913b995a94a6c5916c50d4fabe3f0fea410c1eb22758ef9e` |
| analysis.py | `1a8a6cf35d320d69e3d26c2527443dcc07adddae1c854367be47dc604a0a0101` |
| render.py | `d4b9f56bf05f45c3d29b63fd7d0a2331f393c672efbba0da42af5f707bbbccb1` |

## Data and environment

The source is the immutable THERRA archive with Index16, all spatial partitions, UTC start 2011-12-01 inclusive, UTC end 2026-11-01 exclusive. The end includes a guard month beyond the documented September 2026 sources. The reader truncates memberships to date bounds, so narrowing the interval to GEO overlap would change the lifetime size variable. There is no Index256 dependency, subset index or vegetation filter.

The saved reader audit lists 19,522,467 index rows, 803,155,531 observations seen, 803,059,699 records passed, 14,476,139 delivered clusters and zero emitted detail rows. The three counts of rows, observations and records describe different reader stages. Full records are private and are unnecessary for typesetting. No raw-data redistribution is part of the paper. Access to the frozen archive is essential for reproducing the first stage.

1. For an authorized scientific reproduction, the Orsu Python 3.8 reader supplies `analyze(events, emit)` in `analysis.py` with its standard namespace, including the UTC helper, counters and elementary math. Each event supplies its member sequence with interval start, source code, power, H3 index, confidence, flags and TIX level. The program returns aggregate counts, source profiles, monthly coverage and per-pair results. The code checks per-class membership and power losses and reconciles monthly and total matches. Preserve reader order for the deterministic resampling.
2. The HAL Python 3.12 stage reads `result.json` from the directory set by `INPUT_DIR`. The top-level keys used by `render.py` are `summary` and `audit`. It uses the standard library, Matplotlib with Agg, and DejaVu Sans. It writes the following outputs in its working directory. Reproducing the tables or changing the analysis would require separate authorization. The available evidence does not pin a Matplotlib patch version.
3. Article typesetting is independent of both programs. The revised `manuscript.typ` uses only the two existing PNGs, Typst, Libertinus Serif and DejaVu Sans. Private typesetting requires separate authorization. No network, archive access, reporting program or scientific calculation is needed for that step. A reviewed PDF and its page layout have yet to be verified.

## Reconstructing the estimates

**Membership and area.** Use S, 1, 2 for Suomi NPP, NOAA-20, NOAA-21, and F, E, W for MTG, GOES East and GOES West. Other streams can have influenced archive membership. Only these six enter footprint and power. Validate H3 cell mode, base and resolution at least 8. For area, keep the base and first eight logical digits of each location, counting distinct parents once per event across all six sources, times and power statuses. Use 73.7327598 ha per occupied parent. After excluding footprints below 1,000 ha, lower bounds in hectares are 1,000, 3,000, 10,000, 30,000, 100,000. The last class is open above. This nominal area depends on detections and is distinct from burned area.

**Matching.** Use archived units without recalibration. An event containing both members of any requested pair is a candidate for within-event processing. For each native source, H3 cell, interval start and TIX level, keep the maximum positive finite power once. Treat invalid values as zero for accumulation and repeat diagnostics, allowing no ratio if either side lacks valid power. A partially valid side remains eligible. Sum the retained values in each half-open epoch-aligned 512 s interval. Only paired positive sums contribute. A pair with no joint match has no ratio, and a missing record never receives an imputed counterpart.

**Quantiles and weights.** For percentile p, use the first sorted observation whose cumulative weight reaches p percent. Each matched window carries unit primary weight. The equal-cluster comparison assigns weight 1/n to each of a cluster's n windows. Report Q25, median, Q75, P90, Q75/Q25 and Q75 minus Q25 in that order. The top share takes the largest ceiling(C/10) window counts. Effective C is the square of the window total divided by the sum of squared counts per cluster. Suppress quantiles for C below 10. Standard support requires C ≥50 and effective C ≥30. P90 requires C ≥100 and effective C ≥50. These are reporting safeguards.

**Resampling.** Each of 499 draws samples C clusters with replacement in a given pair and class. Every selected cluster supplies its complete window vector, with multiplicity. For zero-based pair index k in SF, SE, SW, 1F, 1E, 1W, 2F, 2E, 2W and ascending zero-based class j, start the Park–Miller generator at 27823 + 3571k + 127j, with multiplier 48271 modulo 2147483647. For each supported larger and smaller class, combine corresponding replicate numbers from their separate draws. Divide the larger Q75/Q25 by the smaller and subtract the smaller IQR from the larger. Interval limits are the 13th and 487th ordered replicate values. The reported primary contrast spans the extreme supported classes. Other contrasts are diagnostic. The intervals are pointwise and assume independent clusters. They apply to the primary grid and window weighting. They do not account for multiplicity, dependence among clusters sharing regions and seasons, or instrument systematics. The equal-cluster and alternative grid summaries contain point estimates only.

**Sensitivity checks.** Keep the original area assignment throughout. Secondary checks use empirical quantiles from log₂ ratio bins of width 0.01, represented at their geometric midpoints. The exact equal-cluster estimates are separate. Variants are `t32` (256 s), `offset` (512 s starting 256 s later), `t30` (1,024 s), `single` (one native interval per side), `allRows` (include repeated positive rows), `clean` (the strict screen in Section 7), `recent` (2025 onward) and `yearYYYY` (UTC year of primary window start). Single intervals do not guarantee simultaneous scan times. Never interpret a fixed warning value or the confidence byte as a universal FRP quality code.

## Evidence map

| Saved file | Use |
| --- | --- |
| `findings.md` | Pair-specific support, ratios, annual and sensitivity tables, coverage and limitations. The article transcribes rounded summaries. |
| `source_audit.csv` | Source-year power, coding and resolution diagnostics. The candidate repeat tallies appear in the summary and findings. |
| `coverage.csv` | Months containing retained observations or matched windows. |
| `distributions.csv` | One primary pair and size class per row, including exact quantiles, equal weights, pointwise intervals and concentration. Figures 1 and 2 and Appendix A. |
| `matching.csv` | Presence before and after matching, losses, partial sums, repeats, native positions and time multiplicity. Section 4 and Appendix B. |
| `contrasts.csv` | Supported pairs of classes, spread ratios, IQR differences and bootstrap intervals. Table 2 and Section 6. |
| `checks.csv` | Variant-specific clusters, windows, effective counts and approximate quantiles. Table 3 and Appendix C. |
| `ratios.png`, `spread.png` | Existing nine-panel figures for the distributions and spread. |

The desk provides the aggregate evidence, findings text and output names. The mapping above follows the reporting program. The manuscript uses the aggregate evidence and findings, without inferring values from image pixels. Check the figure labels and placement against the appendices when the private proof is authorized.

### Checking the numbers added during review

The abbreviated sensitivity table in `findings.md` prints support and Q75/Q25. For the individual quantiles and effective counts in Sections 7.1 and 7.3 and Appendix C, use the saved aggregate evidence. No extraction from a graph or reconstruction from Q75/Q25 is necessary.

- Under `summary.pairs[code].boxes`, positions 0 and 4 are the smallest and largest classes. Codes are listed in the resampling description. The primary box has exact `q` and also `ci` and `balanced`. The latter contains the equal-cluster estimates.
- Each endpoint's `checks` object has keys `t32`, `offset` and `t30` for Appendix C1–C3. Read `c` (clusters), `n` (windows), `effective` (effective clusters) and `q`. Indices 0, 1, 2, 3, 4 and 5 give Q25, median, Q75, P90, Q75/Q25 and absolute IQR, respectively. These secondary quantiles are approximate. C1–C3 show the two endpoints, with effective C for the larger class only. The table retains no more than two decimal places for these ratios.
- For Suomi NPP / MTG use `SF`, box 4, `checks.t30.q` for Q25 and median in the 1,024 s comparison. Native time multiplicities are in the same box under `audit.multiG` and `audit.t30MultiG`. The short findings also report the percentage for TIX30.
- For the 2025-onward West subset use `SW`, `1W` and `2W`, box 4, `checks.recent.effective`. In each case the number of clusters clears 50 or equals it, while the effective count falls below 30. The recent West cells in Table 3 remain blank for this reason.

## Interpretation boundaries

The primary result is a contrast between distributions conditional on co-detection. The archive cannot resolve full acquisition geometry, scan identity, cloud-free exposure, source-specific version history or historical GOES unpacking. The 2018 East anomaly remains in the sample. The 2025-onward West subset lacks effective support at the largest endpoint. The lower-quartile observation relative to one is a secondary reading of 512 s quantiles. A matched 1,024 s window can contain multiple GEO times and gives a different result. No within-fire count effect, balance by solar hour or view angle, drift history for VIIRS, regional map or calibration follows from these aggregates. No additional study, movie, public release or submission is part of this package.
