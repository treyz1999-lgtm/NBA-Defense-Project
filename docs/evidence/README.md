# NBA Defense Analytics — reconciled evidence

Collected December 2, 2026. User approved the observed **2006–2025 season-ending-year scope**; do not extend it to2000 without additional data. Existing source/data/workbook unchanged. Baseline4b982bac3a8e3e227836791dc82eac6fb70d8a8e; dirty=true during collection.

## Reproduce offline

Create a dedicated Python environment and install `tools/evidence-requirements.txt`, then run:

```powershell
.venv/Scripts/python.exe tools/measure.py
.venv/Scripts/python.exe tools/read_tableau.py
.venv/Scripts/python.exe tools/reconcile_extracts.py
```

No live source pages are requested. Original scraper functions are AST-extracted to avoid its top-level scrape loop. HTML/text parser examples are synthetic fixtures. Hyper extraction reads temporary copies from the existing .twbx and never modifies the workbook.

## Verified data and parser evidence

- **13/13 initial checks pass**. Regular-season600 rows, playoff-team-season320 rows, merged600 rows across20 season-ending years2006–2025; zero duplicate Season+Franchise keys in all three files.
- Every observed season has30 teams, one champion and two finalists. No unmatched playoff keys. Reconstructed one-to-one left join reproduces the saved final dataset:320 matched regular-team keys,280 unmatched regular-team keys with zero-filled playoff values. These are not320 playoff series. Zero outcomes alone do not prove complete parsing of original source pages.
- Synthetic visible/comment-hidden HTML extraction, multilevel headers, missing-table rejection and known series→team-season aggregation pass. An unsupported malformed row is skipped by current code; this is observed behavior, not a complete-source parser accuracy result.
- Five named analysis CSVs are byte-identical despite their different names. Original files were preserved; do not treat them as five correct independent query exports.

## Recovered Tableau evidence

The packaged workbook contains **seven Hyper tables**: row counts5,5,11,600,11,11,600. They include meaningful round summaries, champion mean-rank/top3/top5/finals-advantage snapshots and raw/ranked600-row data. Inventory/schema and audit CSV snapshots are in tableau-extract-inventory.json and tableau-extracts/. These are newly recovered existing evidence, not newly run MySQL queries or a repaired dashboard.

**35/35 independent extract checks pass**: all11 seasonal metric rank fields across600 rows match Pandas `rank(method='min')` in the directions specified by SQL; champion mean/top3/top5 summaries reconcile; the raw600-row packaged snapshot reconciles the committed final CSV. Floating comparisons use explicit relative/absolute1e-9 tolerance, retaining maximum observed differences (about1e-14). The first exact-float comparison exposed round-trip precision noise; no substantive mismatch was concealed.

Independently recomputed descriptive examples among20 champions:12 ranked top5 in DRtg,16 in NRtg,19 in wins; average ranks5.30,3.25,2.65. These are within-season ranks on the saved data, not predictive accuracy, significance or causal effects. Within-season ties use RANK semantics; season lengths vary.

## Gaps and limits

- Root named CSV exports still need replacement/reconciliation if repairing repository/dashboard handoffs. Recovered snapshots avoid needing the user to locate all lost query results, but do not establish a correct refreshed dashboard.
- Finals-advantage and round-summary extracts were recovered but not independently recomputed in full. Actual MySQL execution/import provenance, dashboard UI/filter refresh, original-page completeness and clean end-to-end collection remain optional follow-ups.
- No fresh scraping, timing/adoption result, Tableau UI run, source-data repair, merge, deployment or live KB/context ingestion claimed. Existing self-implementation attribution preserved.

Core dataset/parser/rank evidence is now usable with these qualifications. Raw baseline, extraction inventory, reconciliation checks, dependency versions and source CSV hashes are retained.
