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
targeted recovery. All 234 checks passed in the combined final group.
Sixteen disposable PostgreSQL checks passed with no published ports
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

Application source commit: `29db47783abe` (pushed to `origin/main`).

| Component | Task revision | Pinned ECR digest |
| --- | --- | --- |
| Web | `mbop-web-task:263` | `sha256:15fe2638420c786d5656b6aed2ec803d25241e9b1d5c7df9b7e66edac3fe9d44` |
| Scheduler | `mbop-scheduler-task:205` | `sha256:16d9d11809ba3e4f19eb1d087dce9b44a97b77030ca6e17673d5fb53ea5fe913` |

All 21 EventBridge schedule states, expressions and timezones match the previous
release; only their worker pin changed to 205. Keepa rolling remains disabled.
Web general/receipt pins are 205 and the separate ZFI purchase pin remains 195.
Cloud/local flags and worker Phase 3/Trading settings retain their previous values.
The temporary ECR credential file was removed after both image pushes.

### Explicit listing recovery

Run `c66e4633-26a2-4dea-a7ca-196dcf9fa6b8` completed using seven fresh Browse
reads and one Analytics refresh, without a protected-quota override. Database
capacity gates passed before the plan, target recovery and AWS chunk launch.
The seven targets had no sourcing block or fresh restriction, and scoped action
history was read before reprocessing.

| ASIN / listing | Fresh result |
| --- | --- |
| B00005BZC7 / 920263303590 (Shrek 2) | Open Best Offer; maximum offer $25.15 |
| B0002J9UBY / 198391486410 (Midnight Club 3) | Open Best Offer; maximum offer $190.00 |
| B0009WPZPY / 128000850824 (Mortal Kombat Unchained) | Rejected financially; current ask cannot meet the offer floor |
| B06W564MKT / 187413276307, 398155217565, 404222775842, 168757493636 | All four retain the real ASIN inventory hold from December 17 PST |

The existing administrative dismissal rows remain intact. Fresh Puyo evaluations
are held by the later operator decision, rather than by the obsolete title-only
cleanup action. The recovery batch contains two qualifying rows. The actual
server GET/filter implementation, read locally against production data, returned
both rows and a Buy List total of two. This is data/filter verification, not an
authenticated request to the hosted application.

Receipt: ignored local `tmp/sourcing-recovery-20261218-29db477/receipt.json`;
the completed run's persisted `raw_summary_json.targeted_recovery` also contains
the receipt. Existing protected opportunity rows were not bulk reopened.

### Bounded catalog continuation

Run `b866c368-d8c9-4d06-bb29-25ef9ae68c11` completed its bounded invocation as
ECS task `1d01c8538c3444e7914409c3fd5ae3a1`, using the verified worker 205 digest,
one chunk, at most 150 seeds and 1,000 normal-quota Browse calls. The task ran
December 18, 10:45-10:57 PM PST, exited 0 and released its catalog lease.
The persisted sourcing-run status is intentionally `partial`, with stop reason
`manual_chunk_limit`, because the invocation stopped after one chunk while the
cycle still has work. This is distinct from the original crash.

Startup refreshed cycle 218 without resetting completed discovery and admitted
39 newly eligible ASINs (1,704 to 1,743 total). This includes B07TTHZRKX,
B0BHLFLRM6 and B0BQJZ8WCB with explicit US-marketplace MF seller-SKU provenance;
the increase also reflects current eligibility/catalog freshness and is not
attributed entirely to MF. The worker reconciled all nine obsolete history-only
listing waits across four cycle items. Independent evidence and real decisions
retain their own gates.

The chunk completed 147 ASINs using 352 Browse calls and scored 31 candidates.
After normal prior-action handling and duplicate compaction, this run added seven
open recommendations: one Buy Now, five Best Offer and one multi-unit. Six rows
retain Watching, four retain Purchased Pending Match, nine are dismissed and five
are rejected. These stored rows are not all actionable opportunities. Initial
listing snapshots were created for 17 retained positive/workflow rows.

Three ASINs retain unresolved listing evidence; other fully evidenced listings
for the same ASIN can still qualify:

| ASIN | Remaining evidence gate |
| --- | --- |
| B004VQBWCY | One listing lacks Game Name; Trading admission respected protected operational capacity and deferred that fallback until the midnight reset |
| B072JZB85B | One listing has incomplete Game Name, buyer shipping and currency evidence |
| B00008KTRS | One listing lacks verified buyer shipping |

The retained error text records those per-listing deferrals; it is not the
previous `KeyError` or a blanket offer-history block. No protected override was
used and no unknown shipping was replaced with zero.

Cycle 218 now has 611 completed ASINs of 1,743, with 1,132 remaining, compared
with 464 completed before this recovery. Normal Browse remaining was 3,821 after
the chunk. The unchanged daily schedule at December 19, 12:10 AM PST continues
the existing cycle with worker 205 after the provider reset.

### Observed final Buy List

The actual server GET/filter implementation, read locally against production
data after both recoveries, returned HTTP 200 and **nine actionable unique ASINs**:
one Buy Now, seven Best Offer and one multi-unit. This comprises the two explicit
recoveries plus the seven new catalog recommendations. Real holds, purchases,
watch decisions, declines, exclusions and duplicate handling remain in force.
The existing warning correctly describes offer history as advisory.

| ASIN | Type | Listing |
| --- | --- | --- |
| B003DNH95K | Buy Now | 336920190191 |
| B002TDIEDQ | Multi-unit | 227640602767 |
| B0002J9UBY | Best Offer | 198391486410 |
| B00005BZC7 | Best Offer | 920263303590 |
| B002I0GXWO | Best Offer | 147647458515 |
| B004VQBWCY | Best Offer | 315717770141 |
| B003M986MU | Best Offer | 168903264991 |
| B003HO0RPE | Best Offer | 405951988976 |
| B00008KTRS | Best Offer | 146173264581 |

This is an observation at recovery completion; subsequent operator actions and
normal scheduled work can change the count. The full cycle is not complete.

### Verification limits

The browser helper still fails at startup with Windows `os error 3` (path not
found). Authenticated production UI verification remains outstanding; neither
the local build nor the server-handler data check substitutes for that check.
The documented `scripts/aws-web-status.ps1` verification confirmed web revision
263 at steady state, desired/running 1, pending 0, one COMPLETED deployment, and
build SHA `29db47783abe`. The running task's actual image digest matches the
release table, and its load-balancer target is healthy. Recovery status and
persisted results were verified after the worker stopped successfully.
