# Sourcing reliability and coverage repair - December 18, 2026

The operator approved implementing the findings in
[the opportunity audit](../sourcing_opportunity_audit_2026-12-18.md), followed by
normal guarded reprocessing. This release requires no schema migration.

## Resulting behavior

- Catalog summaries tolerate diagnostics without a message, including persisted
  checkpoints on the actual CLI path. An absent message cannot abort the cycle.
- The lease-owning catalog worker reconciles obsolete history-only waits in the
  active cycle, makes their items due and obtains fresh listing evidence. The
  reconciliation is bounded and restart-safe. Independent missing-evidence waits
  and review states keep their gates. Scoring acknowledgment no longer treats a
  stale account-history diagnostic as a global veto; protected saved decisions
  remain protected even when their old diagnostic cannot be rewritten.
- PSP hardware wording is excluded from core game identity while platform remains
  independently compared. Black Label is retained as Standard packaging/edition
  evidence. ESRB-code removal requires a structured rating and restoration of
  the complete Amazon reference name, preserving meaningful product words such
  as Other M. Wrong platforms, sequels, editions, contents and condition still
  block recommendations.
- Compact PlayStation2/3/4/5 aliases are canonical across Python and server-side
  TypeScript. Repeated compact platform annotations no longer narrow the query.
- Only the exact proven wholesale-title cleanup action can be disregarded on a
  fresh evaluation with independent purchase, sales or seller-listing provenance.
  Earlier and later real decisions remain in force. New source ASIN/catalog/SKU
  identity must agree. Old protected opportunity rows are not bulk reopened.
  API listing filters apply the same scoped rule, retaining purchases and physical
  condition/relisting dismissals. Bounded recovery uses the shared history owner.
- Full-catalog seeds admit observed MF listings as well as FBA listings. Seller
  SKU identity retains the explicit marketplace and method; unknown/foreign scopes
  are unresolved. The prior FBA preference is retained for dual-method ASINs.
  Independently owned MF listings are not excluded merely because they also occur
  in wholesale research. Unowned/unselected research still cannot enter this way.
  Backend inventory need includes current Amazon-listed MF stock from configured
  accounts, alongside FBA stock, without using physical lot balances or selecting
  another method's SKU. Flipmine's adapter keeps these reads scoped to its ASINs.

The minimum sale reference ($20.99), minimum profit ($5), minimum ROI (40%),
60%-of-ask offer floor, operator restrictions and quota allocations are unchanged.

## Validation

The focused Python group covers catalog recovery, incremental processing, parent
retry/completion, typed identity, edition and wording policy, discovery, feedback,
ASIN history, MF admission, fulfillment scope, current inventory, Flipmine and
targeted recovery. All 232 checks passed; two additional recovery-helper checks
also passed. Sixteen disposable PostgreSQL checks passed with no published ports
or production database connection. Nine current Node suites, focused lint and
the Next.js compile/type/build checks passed.

New regressions reproduce saved missing-message diagnostics through the real
CLI, enforce fresh evaluation after legacy waits, preserve independent evidence
deadlines and acknowledgment, validate the bounded startup reconciliation,
and exercise the positive metadata cases alongside wrong-product/edition/condition
controls. Administrative history controls preserve previous real decisions and
require independent ASIN/provenance agreement. MF tests cover owned research overlap,
unknown/foreign mappings, conservative pricing, FBA preference and observed stock.

The older `reviewRouting.test.mjs` frozen capture is incompatible with the current
unchanged latest-runs request (`limit=20`). It fails before the changed action
filters on an uncaptured URL. It was not treated as a passing release gate; the
current actual-GET suites and 120 Python/API/UI indicator comparisons passed.

## Deployment and recovery plan

Verified targets: AWS account `297464765814`, region `us-west-2`, cluster
`mbop-cluster1`; Supabase `froeucjkcepuhgwisped`. Release bases are web task 262
and scheduler task 204. Deploy both code paths and align web general/receipt pins
with the new worker, preserving ZFI's separate revision 195 pin.

Before recovery the database gate passed: PostgreSQL up, about 1.54 GiB available
memory, 0.50 GiB free swap and 8.70 GiB free disk. Paid-plan disk/IO considerations
still apply; a bounded run is not permission to bypass capacity checks.

Use a fresh explicit-target receipt for at most seven affected listing reads
(PSP/Shrek/Midnight Club plus the four Puyo listings), through the normal scorer,
current context, prior-offer limits and duplicate compaction. The helper's existing
ten-request/two-Analytics-refresh bounds remain; no protected override is planned.
An ended/removed target is retained in the receipt without preventing its peers
from being evaluated.

Then resume the existing active cycle, preserving its discovery checkpoints.
Use the current live ECS network/IAM configuration and a bounded invocation with
`--single-chunk --seed-chunk-size 150 --max-api-calls 1000`. The daily schedule
continues the remaining work with the same deployed fixes. No new Google tabs,
full orchestration group, extra schedule, queue reset or direct marketplace write
is part of this recovery. Check task exit, persisted run/cycle results and actual
Buy List filtering; do not equate generated rows with actionable unique ASINs.

## Deployment and recovery receipt

Record source commit, image digests/task revisions, reprocessing receipts and
observed production results after deployment. Authenticated browser verification
will be attempted; the prior helper-start failures must not be presented as a
successful UI check.
