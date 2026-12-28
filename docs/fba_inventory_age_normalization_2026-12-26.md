# FBA planning age normalization - December 26, 2026

Status: web277 and workers216/217 are deployed and verified at the ECS/data
replay level. Authenticated browser verification is blocked. Application of
the bounded recovery still requires separate approval. See the [deployment receipt](aws/RELEASE_2026-12-27_FBA_AGE_NORMALIZATION.md). No live data was changed for this
investigation and no Amazon report was requested/downloaded.

## Cause and representation

Amazon's [official FBA report attribute reference](https://developer-docs.amazon/sp-api/docs/report-type-values-fba)
lists the legacy oldest-age total as unavailable in the US and several EU
stores, and lists the two replacement split fields. This implementation
verifies/maps the US representation; other marketplaces retain supported
legacy totals without guessing that unsupported split fields have equivalent
semantics. Future EU split enablement requires its own marketplace verification.

The importer previously read only `inv-age-365-plus-days` and converted an
absent field to zero. It now sums complete nonnegative integer
`inv-age-366-to-455-days` and `inv-age-456-plus-days` values for the US into
the existing `inv_age_365_plus_days` column. The historical column label is
retained for compatibility; day 365 remains in the 271-365 bucket.

A complete US split takes precedence even if the legacy total disagrees or
the split explicitly sums to zero. The two representations are never added
together. A complete legacy value remains a fallback (including legacy-only
US saved reports and non-US marketplaces). A partial split without a complete
supported total is unknown. No one-sided sum, assumed zero, negative/fractional
quantity, fee-assessment bucket or available-quantity cap is used.

All five normalized age fields now distinguish unknown (`null`) from explicit
zero. The raw report row, including both original split strings and any legacy
value, remains unchanged in `raw_planning_json`. No extra normalized split
columns or schema migration is required: the existing fields are nullable and
the raw JSON already preserves the source values.

## Saved report reconciliation

Verified Supabase project: `froeucjkcepuhgwisped`. Exact report run
`dfa3bb43-3560-47b4-8d7b-c3a853a78e71`, Amazon report `1203741020813`,
snapshot date **December 25**, imported December 26 at 04:34 UTC (December 25,
20:34 Pacific). All 1,210 rows contain both split fields; none has the legacy
field. Of these, 254 have complete integer split values; 956 have all age
cells blank, and no row has only one blank split cell. Those 956 report zero
available units. Stored 365+ sum is zero; raw split sums are **21 + 34 = 55**.
The old importer also incorrectly materialized the 956 all-blank age records
as explicit zeroes. The proposed recovery restores their five age fields to
null in a separate guarded step within the same transaction.

| Seller SKU | ASIN | 366-455 | 456+ | Recovered 365+ |
| --- | --- | ---: | ---: | ---: |
| 1030912249 | B016KAKD7S | 10 | 0 | 10 |
| 1041418871 | B07DDD9CPN | 1 | 0 | 1 |
| 1063376019 | B00503E9UO | 1 | 0 | 1 |
| 1064901508 | B003VN0U1M | 0 | 10 | 10 |
| 1066393116 | B002BDTZU0 | 0 | 4 | 4 |
| 1066662989 | B00BSELY9I | 4 | 0 | 4 |
| 1068811450 | B000L422L0 | 0 | 17 | 17 |
| 1068811461 | B00KTNU40E | 3 | 0 | 3 |
| 1068811462 | B08JHP4Q7Y | 0 | 3 | 3 |
| HL-H60V-NB97 | B00GLZQR96 | 2 | 0 | 2 |

The ten raw rows' relevant age/identity fields and full-row PostgreSQL MD5
guards are captured in
[the regression fixture](../tests/fixtures/amazon_planning_age_2026_12_25.json).
This is an age-only projection, not a replacement for the full saved raw JSON.
An earlier run, `cb990314-07ce-4e03-b4d0-5e8bfc5b1d21`, report
`1203040020812`, snapshot December 24, has the same 21/34 omission; it is
outside the proposed December 25 report recovery. This establishes historical exposure
but does not authorize a whole-history backfill.

This was an age-classification omission, not missing physical inventory.
Some age totals differ from available quantity; retain Amazon's reported age
evidence rather than capping/reallocating units. The affected SKUs may have
other age bands, unavailable units, newer stock, recent sales or listing issues.

## Advisor behavior and impact

The advisor reads the normalized column from the latest imported report. It
already selects the oldest positive age bucket, so recovered rows carry a
365+ age signal rather than falling back to purchase dates or appearing fresh.
Mixed fresh/old stock still uses the oldest age for its existing advisory tier;
aged-capital summaries use only units actually in aged bands.

Previously the API also coerced missing age values to zero. It now returns
nullable age fields and `planning_age_data_status` (complete/partial/missing).
When a saved planning row is incomplete, it cannot certify fresh stock from
other known buckets or a recent purchase date; the ordinary pricing branch
returns Needs Data with no target. Missing report rows retain the established
purchase-date fallback. Explicit all-zero rows are complete but do not invent
a positive Amazon age bucket; the existing fallback behavior remains.

The page preserves partial/missing status in age filters/displays and warns
when age-capital totals exclude unknown-age rows. API and page summaries agree.
Existing Informed recent-sales exclusions, listing/unsellable handling,
target-price formulas, discounts and floors remain unchanged. Consequently,
55 recovered units do **not** mean ten new live liquidation recommendations:
the production advisor's current inventory, sales and other gates still apply.
No Amazon/Informed price, listing, setting, rule, cost or inventory quantity is
written by the fix.

## Verification

- Four Python tests exercise actual TSV parsing, header aliases, snapshot
  normalization and insert payloads; split-only, legacy-only, overlapping
  totals, partial/missing/invalid fields, explicit zero and mixed stock.
- A cross-language Node test invokes that pipeline and the actual advisor row,
  tier and summary functions plus page age display/filter/summary functions.
  It replays all ten saved rows (55 units), preserves explicit zero and
  unknowns, tests existing recent-sales exclusion, and verifies a 100-fresh /
  5-old fixture at a synthetic $10 cost has $50 aged capital, not $1,050.
  These are controlled end-to-end data-path checks, not live HTTP verification.
- Five disposable PostgreSQL tests execute the proposed recovery SQL:
  default rollback leaves every field unchanged; committed fixture recovery
  corrects the ten positive totals and exactly 956 unknown-age records without
  changing other columns; repeat attempts are rejected; missing rows,
  changed raw hashes or changed unknown-age evidence abort the entire
  transaction. The local age-only
  fixture hashes substitute for full raw hashes only inside those tests.
- Local `npm run build`, including TypeScript, passed. Full-file lint reports
  four pre-existing errors (two explicit-any API errors, and page
  loadAdvisor/Date.now hook errors), all reproduced against unmodified HEAD.
  No dependency changes or broad syncs were used.

Commands:

```powershell
.venv/Scripts/python.exe tests/test_amazon_inventory_planning_age.py
.venv/Scripts/python.exe tests/test_inventory_planning_age_recovery.py
node --test web/app/api/amazon/repricing-advisor/ageNormalization.test.mjs
# From web/
npm.cmd run build
```

## Approval-gated migration/backfill and release plan

1. Review the source, fixture, tests and
   [bounded recovery SQL](../sql/2026-12-26_reconcile_saved_inventory_planning_age.sql),
   then approve the exact report-scoped DML (ten positive corrections plus
   956 unknown-age corrections). Commit/push and deployment were authorized
   separately on December 27; the recovery remains unapplied.
   No schema or shared migration-ledger change is needed.
2. Before writing, verify the project and tiny read health, recheck current
   imported report identity, and export all 966 complete before-images outside
   Git. Reconcile any newer saved report separately; do not request a report
   or expand this manifest implicitly.
3. After deployment approval, build the committed scheduler from
   `Dockerfile.scheduler` using the current inventory task configuration.
   Readback on December 26 found `mbop-fba-inventory-daily` enabled on
   scheduler206, `cron(30 20 ? * * *)` in America/Los_Angeles, group
   `fba-inventory-daily`. Update only that schedule's image/task target,
   preserving cadence, command, resources, IAM and networking. Do not launch
   this group as verification: it would request an Amazon report.
4. Deploy the web through `scripts/deploy-web.ps1` and verify
   `scripts/aws-web-status.ps1`. Ensure manual inventory-planning launches use
   the fixed worker too. Preserve sourcing, receipt and ZFI independent task
   settings. Do not pass the existing web scheduler override switch blindly:
   it also rewrites the receipt pin. No sourcing/repricing business settings
   or provider-write capabilities should change.
5. Rehearse the exact SQL in one transaction. It locks the ten manifest
   rows, verifies IDs, report, marketplace, date, old zero totals, raw hashes,
   valid split evidence and the 10-row/55-unit expectation. The separate
   unknown-age step locks exactly 956 rows of that same report whose source
   age cells are all blank and normalized age fields are all zero. It restores
   only their five age fields to null; an unexpected count aborts both steps.
   Explicit known zeroes in the other 244 rows remain zero. The checked-in
   script ends with ROLLBACK. After approval and successful rehearsal, apply
   with only the final transaction terminator changed to COMMIT. Abort and
   reconcile on any mismatch; do not force or bulk-reimport.
6. Compare before/after by exact snapshot ID: only age fields change,
   ten positive totals (+55 units) plus 956 all-unknown age records. Raw JSON,
   capture dates, quantities and report run
   metadata stay unchanged. Check latest-report selection so historical
   recovery is not mistaken for a change in today's advisor.
7. Verify the authenticated AWS-hosted repricing page and API in a browser:
   exact build, corrected 365+ signal, unknown-age Needs Data behavior,
   filters and mixed-stock summaries. Do not use localhost/local builds as
   production proof and do not trigger refresh, price writes or settings.
   Record actual task/image/rollout and hosted results in a release receipt.
   If the browser helper is unavailable, state that verification is blocked.
8. Rollback web/worker targets to captured prior revisions if needed. A data
   reversal must restore only the captured original age fields, scoped by
   exact IDs and expected corrected totals/raw hashes; never reset a newer
   snapshot or erase raw evidence. Historical December 24/all-report recovery
   requires a separate bounded manifest and explicit scope approval.

Current status: source, tests, saved-report fixture and recovery plan are
included in the authorized December 27 commit/push. Deployment completed December 27; see the linked receipt for exact worker/web
identity and verification limits. No production backfill has been performed. The checked-in SQL still ends with
ROLLBACK and is not a schema migration.
