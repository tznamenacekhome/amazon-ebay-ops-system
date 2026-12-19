# Pending expandable batch contents

Release authorized December 18, 2026; the earlier hold is lifted. See
`RELEASE_2026-12-18_COMBINED_WORKFLOWS.md`. This feature itself requires no migration.

The **Batches Listed** table uses a left-hand expand/collapse caret instead of
Open. The expanded panel groups contents by ASIN and then source order, including
condition, saved MSKU, active/listed/recovery quantities and costs. Separate cost
allocations under the same order retain their own lines. Expanding a row leaves
the current tab and Prep Queue selection unchanged. Completed batch contents use
saved export snapshots, independent of current inventory. Drafts use their saved
quantity map with bounded current source reads and are explicitly labeled.

The list loads at most 100 batches. Expansion requests one batch's contents
through `/api/amazon-listing-batches?id=<uuid>&contents=1`; exported batches read
only that batch and its saved allocations. Draft source reads are restricted to
the saved positive quantity selection (at most 500 entries). This endpoint skips
current SKU lookup and listing-completion reads. Group/order totals remain
server-side; unknown costs are not replaced with zero. No production writes,
external provider calls or schema applications are part of this work.

Local validation covers ASIN/order grouping, preserved split costs and MSKUs,
duplicate invoice references, recovery transfers, unknown/zero costs, empty
states, read-only API behavior, draft selections and existing listing behavior.
Commands and operating details are in `docs/mf_listing_batches.md`.

The existing `app/fba/page.tsx` lint baseline has one `set-state-in-effect` error
at line 213 and five warnings. Running ESLint on the HEAD version through stdin
reproduces the same findings. This change only removes its Open callback; the
new batch components, contents projection and API route pass focused lint.

Local results: the batch contents render/grouping suite, listing API suite and
existing listing form suite pass; `npm run build` completes successfully. No
authenticated production verification has been performed while deployment is held.

When the combined release is authorized, use a clean release checkout containing
only the intended changes, deploy with `scripts/deploy-web.ps1`, confirm stable
ECS task status with `scripts/aws-web-status.ps1`, and verify expansion/collapse
on authenticated production FBA/MF batches. Do not save or relist inventory for
verification. The separate pending full-order editor still requires its own
migration workflow before its matching web release.
