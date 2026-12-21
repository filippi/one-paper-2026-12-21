# Independent review · Sonnet 5.5

**Did the draft answer the approved question?**

Yes, within its stated limits. The question was how the distribution of summed VIIRS over summed geostationary FRP varies with cluster size, and whether the spread narrows. The draft answers it for all nine pairings with support counts, effective cluster counts, whole-cluster bootstrap intervals and equal-cluster weighting. Its answer is that, among co-detections in 512 s windows, the ratio does not narrow. Median, P90, Q75/Q25 and absolute IQR all increase from the smallest to the largest lifetime-footprint class.

I checked the headline numbers against the supplied findings. They agree: the Table 2 fold contrasts and intervals, the cluster totals, and the 1,020,736 eligible clusters, which equals 14,476,139 − 1,648,989 − 11,806,414. The Table 3 sensitivity cells, the Appendix A rows, the support figures for the NOAA-21/West largest class and the 2025-only Suomi NPP/MTG widening (2.77 to 3.43) also match. Direction is preserved under the 256 s, shifted, 1,024 s, single-interval, strict, all-repeats and recent variants, and under equal cluster weighting. The code matches the described methods in the places I examined (quantile definition, whole-cluster bootstrap, H8 parent extraction, repeat handling).

**Fatal objections**

I found none. The central claim is descriptive, conditional on co-detection and on lifetime footprint class, and the draft states that scope plainly. Its mechanistic discussion is framed as possibility, and it does not claim to have refuted the averaging idea or ranked the sensors.

**Required corrections before release**

1. **Location claims are broader than the robustness evidence.** The abstract and conclusion state that medians and P90s are higher in the largest class. The draft's own Section 7.1 shows the largest-class median falling from 1.91 to about 1.24 under 1,024 s windows. Table 3 reports only Q75/Q25 for the alternative windows, so the direction of the median and P90 contrast is shown only for the primary window. Either report the alternate-window medians and P90s for both endpoint classes or state that the location result is specific to the 512 s window.
2. **Some figures cannot be verified from the supplied evidence.** The T30 median of about 1.24 and Q25 of 0.66 for Suomi NPP/MTG in the largest class do not appear in the supplied findings, which give only the fold for that variant. Neither does the "17–19 effective clusters" for West in the 2025-onward subset. They may be in the CSVs but should be confirmed.
3. **The Section 6 heading and framing overreach.** "Wider distributions despite more detections" implies a test of the averaging hypothesis. Detection counts per window rise across classes, but the design stratifies by lifetime footprint, not by simultaneous active detections. Class also tracks geography, season, local hour, era and viewing angle. The draft says this in Section 1 and Section 8, but the heading and Section 6 text should match it.
4. **The abstract should carry the dependence caveat.** The bootstrap treats clusters as independent. The nine pairs share clusters, and regional and seasonal conditions are common to many large fires. This matters most for MTG, where the contrast is only about 1.2 and the data span 21 months. The caveat appears only in Section 3.3. The abstract's sentence that all nine intervals lie above one should say these intervals are conditional on cluster independence.
5. **Size is partly endogenous to the compared quantities.** The footprint is built from detections of all six streams, including the two being compared. The same fire therefore gets a larger footprint in an era with more platforms, and the numerator and denominator help define the class. The draft notes the platform effect in Section 8.1. It should also say this limits the reading of class as a fire attribute.
6. **Pooled spread mixes between-fire and within-fire variation.** The pooled Q75/Q25 mixes between-fire heterogeneity with within-cluster temporal variation, which is not the random-error cancellation in the motivating idea. The draft should state this as a limit on what the spread measures.

**Ideas for later work, not blockers**

- Stratify by the number of active detections per window, or by local solar hour and viewing angle, to separate lifetime size from within-window sampling.
- Decompose between-cluster and within-cluster variance, and use a block bootstrap by region and season.
- Produce the optional median and P90 maps, which the draft does not mention were skipped.
- Report equal-weight intervals.

**Publication recommendation**

The scientific claims are adequately supported as descriptive, conditional results. Items 1 to 4 are wording and reporting fixes that do not change the findings. Publication need not be held on scientific grounds, provided those corrections are made. I did not run any analysis; this review rests only on the supplied evidence.

REVIEW PASS

# Editorial advice · Neon

Neon unavailable for this draft.

# Final review · Sonnet 5.5

**Was the approved question answered?** Yes, as a descriptive comparison of co-detections across lifetime-footprint classes. In the primary 512 s windows, all nine pairs show a wider Q75/Q25 and larger absolute IQR in the largest class than in the smallest, so the expected narrowing did not appear between these endpoints. Median and P90 rise through all five classes. Spread does not rise at every step, and the draft says so for MTG. The draft also correctly leaves open whether more simultaneous detections within a fire improve precision, which this design does not test.

**What I checked.** The headline contrasts, Table 2 point estimates, Table 3 cells, Section 5 examples, cluster accounting (1,020,736 eligible clusters), endpoint selection counts and the 2018 and 2025 diagnostics agree with the supplied findings where I compared them. The program excerpts match the described quantiles, whole-cluster resampling, footprint cell extraction and repeat handling. I ran nothing.

**Fatal objections.** None. The claims are tied to co-detection, the 512 s window, observed footprint and archived scaling. Dependence between clusters, the influence of the observing system on size, pooled between-cluster and within-cluster variation, and the unresolved GOES history are all disclosed. Publication need not be held on scientific grounds.

**Limits of this verification (check before release).** The structured summary supplied to me is cut off, and the CSV files are named but not included.

- **Appendix C:** I could confirm many cluster and window counts, but only some of the alternate-grid medians, P90s and effective counts. The sentence in Section 7.1 that all nine pairs keep higher values on every grid therefore rests partly on the draft's own transcription. Compare the whole appendix with `checks.csv`.
- **Section 6.1:** The successive-class point ratios agree with the rounded spreads, but I could not see their intervals. Check them against `contrasts.csv`.

A mismatch in either would need correction and, if it changed a direction, another review.

**Recommended wording, not a condition of passing.**

- Section 7.2 should say that the size of the MTG contrast is sensitive to screening, not only the apparent flattening. For Suomi NPP / MTG, the largest-to-smallest spread ratio is about 1.23 in the primary sample, 1.8 under the strict screen and 1.16 with 1,024 s windows. The direction is unchanged.
- The conclusion could state directly that the spread did not narrow from the smallest to the largest class, since that answers the motivating intuition most plainly.

**Later work, not blockers.** Stratify by simultaneous detection count, local solar hour and view angle. Separate within-cluster from between-cluster variation. Resample by region and season, add intervals for equal-cluster weighting, and produce regional maps where support allows.

REVIEW PASS

# Responses

# Response to the independent review

**Decision.** I support retaining the paper as a descriptive comparison of archived co-detections. I see no scientific reason to hold the revised draft on that basis. The evidence cannot support a causal account of widening, a calibration, or a conclusion about precision at a fixed number of simultaneous detections. The draft remains private. The independent scientific review was available. The separate editorial service was unavailable, so no editorial assessment is attributed to it.

The original question appears verbatim in Section 1. This revision uses only the saved findings, the structured aggregate evidence, the source record and the existing program definitions. The nine pairs, lifetime size classes, primary weighting, figures and programs are unchanged.

## 1. Scope of the median and P90 claims

**Accepted.** The abstract, Section 5, Figure 1 and conclusion now identify the primary 512 s windows explicitly. Section 7.1 and new Appendix C show what changes with the time grid. C1–C3 report the archived median and P90 estimates in *both* endpoint classes for every pair at 256 s, at 512 s shifted by 256 s, and at 1,024 s. The tables give cluster and window counts and the larger class’s effective count. These are approximate binned point estimates. The available bootstrap intervals apply to the primary window weighting only.

Two comparisons matter. Holding the large class fixed, the Suomi NPP / MTG median is 1.91 at 512 s and about 1.24 at 1,024 s. Holding the 1,024 s grid fixed, the smallest and largest classes have medians of about 0.83 and 1.24, and P90s of about 2.63 and 5.30. Thus the changed level across grids does not demonstrate a reversal between sizes. The alternative results concern endpoints, with no claim about every intermediate step, a common set of windows, or invariance of ratio levels. The original Table 3 concerns spread only.

## 2. Values absent from the short findings

**Confirmed against the saved structured summary.** The reviewer is right that the plain-text sensitivity table alone cannot verify these values. The checks below use the original aggregate fields directly. No assumption about unseen CSV contents is needed.

- The larger endpoint in `summary.pairs.SF.boxes[4].checks.t30` has 1,089 clusters and 102,103 windows. Its `q` entries begin with Q25 0.662044455, median 1.235418637, Q75 2.522754818 and P90 5.296355642. Section 7.1 reports Q25 ≈0.66 and median ≈1.24. The smaller endpoint in `boxes[0].checks.t30` has median 0.832198735 and P90 2.629885520. The counts for multiple GEO intervals come from `boxes[4].audit.multiG` and `t30MultiG` for SF, with the longer-window percentage given in the saved findings. The lower quartile no longer supports the primary 512 s bound relative to unity at 1,024 s.
- For each West pair, the path is `summary.pairs[code].boxes[4].checks.recent`. The table gives the fields `c`, `n` and `effective`. Section 7.3 now gives pair-specific actual and effective cluster counts in place of a range.

| VIIRS / GOES West, 2025 onward, ≥100,000 ha | Code | Clusters | Windows | Effective clusters |
| --- | --- | ---: | ---: | ---: |
| Suomi NPP | SW | 52 | 1,086 | 17.129935 |
| NOAA-20 | 1W | 50 | 1,103 | 17.494342 |
| NOAA-21 | 2W | 51 | 1,116 | 19.099157 |

All three effective counts fall below the support rule of 30. I retain the dashes in Table 3 and exclude these cells from statements about supported sensitivity results. The full-period West estimates remain in the primary comparison. A field guide for the evidence is in the README.

## 3. Detection counts and the averaging hypothesis

**Accepted.** Section 6 is now “Spread by lifetime footprint and sampling weight.” The Suomi NPP / MTG counts describe the number of contributing native cell–time combinations. The study grouped by lifetime occupancy. The observations do not hold geometry, year, geography, season, local hour or the number of simultaneous components fixed. Shared retrievals also prevent an interpretation of these counts as independent measurements. The neutral title, opening question and conclusion now distinguish this comparison from a test of within-fire error cancellation.

## 4. Dependence and uncertainty

**Accepted.** The abstract states the independence assumption attached to the nine pointwise intervals and the possible effect of shared regional and seasonal conditions. Section 3.3 explains how whole-cluster resampling retains dependence among windows of a given cluster. Dependence between clusters remains outside these intervals. Pairs can share fires and do not provide nine independent replications. Table 2 and Section 8.2 flag the coverage of only 21 matched months for MTG. The magnitude of any change in uncertainty under regional or seasonal resampling is unknown.

## 5. The observing system helps define size

**Accepted with a qualification.** Sections 2.3 and 8.1 make explicit that the same detection can enter a power sum and establish occupancy of a cell. The two compared products and the four other streams can all influence size. FRP magnitude is absent from the cell count. For fixed membership, an extra platform enlarges the union only if it contributes a previously unoccupied cell. More platforms therefore *can* enlarge a footprint. Enlargement is not automatic, and moving into another class also requires crossing a boundary. The class describes observed occupancy rather than an independently measured physical fire area. The direction of any resulting selection effect is unresolved.

## 6. Pooled variation

**Accepted.** The abstract and Sections 3.2 and 8.1 now explain why either differences between clusters or changes within clusters can widen the pooled distribution. Even constant ratios within fires can yield a broad pooled distribution if their levels differ. Reweighting changes how much each cluster contributes while keeping its full set of window ratios. Neither weighting estimates a variance decomposition, and Q75/Q25 has no additive decomposition asserted here.

## Suggestions outside this revision

The existing aggregates lack the joint window-level information required for conditioning on detection counts, local solar hour and viewing angles, for regional mapping with support, or for separating within- and between-cluster components. Section 8 explains the absence of maps and the limits on interpreting overpass drift. The saved summaries also lack regional and seasonal resampling blocks and bootstrap intervals for equal-cluster weighting. Figure 2 and Section 6 identify the latter as point estimates only. These open questions do not prevent answering the pinned descriptive question.

Historical GOES scaling and the cause of the 2018 East anomaly remain unresolved. The private typeset proof and figure placement have not been inspected. This review response confers no authority to render, distribute or publish.
