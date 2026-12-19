# Cached listing shipping authentication repair - December 19, 2026

## Problem and resulting behavior

The December 19 scheduled catalog run `770a185f-1ac5-43a6-b032-8257502aaba5`
searched 698 ASINs, then failed at offset 698 at approximately 1:13 AM PST.
CloudWatch for scheduler task `cd5811b5e2704d8f908de38a6bd6aba4` identifies
`ListingRouter._get` requesting `GetItemShipping` with an unset `user_token`.
The XML request serializer raised `AttributeError: 'NoneType' object has no
attribute 'replace'` before making the request.

A new router initializes its token lazily during `GetItem`. Reusing persisted
Trading evidence bypassed that method, so a viable cached listing needing
calculated shipping could reach the quote without authentication. This is
separate from the missing-message diagnostic repaired December 18. The old
offer-history waits remain cleared and current offer history is fresh.

`ListingRouter.trading_call` now owns lazy token loading for both `GetItem`
and `GetItemShipping`, retaining the existing transport and priority. Fully
usable cached evidence still requires no authentication or provider quota.
An authorization failure follows the normal provider fallback/defer path;
unverified shipping cannot become zero or a purchasing recommendation.

No schema migration, matching/financial threshold, quota allocation, operator
decision, inventory hold, schedule cadence, or marketplace-write change is part
of this release.

## Validation

The persisted-cache regression was first run against the old implementation and
reproduced the exact production XML serializer traceback without provider reads
or database writes. It now succeeds through the real Trading request serializer,
with only a shipping quote, using the loaded fixture token and the expected
destination and quantity. Additional checks cover one token load shared by fresh
GetItem and its shipping quote, token-failure Browse fallback, unresolved shipping
remaining deferred, and fully cached reads avoiding authentication entirely.

All 167 checks passed across listing evidence, persisted evidence reuse, sourcing
evidence contracts, catalog recovery/incremental/retry/completion, eBay discovery
and Flipmine import. Provider and capacity failures in those tests are simulated.
The built scheduler image also passed all 65 listing-evidence/reuse/contract
checks, using read-only fixtures with Docker networking disabled.

## Deployment and recovery plan

Verified production targets: AWS account `297464765814`, region `us-west-2`,
cluster `mbop-cluster1`; Supabase `froeucjkcepuhgwisped`. Release bases are scheduler
205 and web 263. Deploy the committed worker, update all existing schedule pins,
and align web general/receipt worker pins. Preserve ZFI's separate revision 195
pin and the disabled Keepa rolling schedule.

The pre-repair Buy List data/filter check returned 19 actionable rows: 16 Best
Offer, one Buy Now, one auction and one multi-unit. Cycle 218
(`38b944f1-349f-4b93-ae08-470930604cbd`) has 1,309 searched of 1,743 ASINs,
with 434 remaining (380 pending, 50 retryable failures, four paused).

Recovery must pass the normal database capacity and catalog lease gates. Use one
bounded AWS chunk, at most 450 seeds and 1,500 Browse calls, preserving existing
discovery checkpoints and all evidence/identity/financial/user-action gates.
No protected-quota override is authorized or needed for this plan. This work adds
database and API load; inspect current memory, swap and disk headroom before
launch and retain the existing pressure guard throughout. Do not claim a completed
full cycle if legitimate deferred/review work remains.

## Deployment and recovery receipt

Source commit `2fcc4db18b7a` is pushed to `origin/main`.

| Component | Task revision | Pinned image digest |
| --- | --- | --- |
| Worker | `mbop-scheduler-task:206` | `sha256:6fd9552ebd4c370016b1303d10d60de2ef5fd7007791188716a235b02c3136d2` |
| Web | `mbop-web-task:264` | `sha256:9e1ee7e343b6c91dc6c69c2cc070793e4f94fb4ef421bc0720c5a56665cec595` |

The temporary ECR credential file was removed after both image pushes. The web
image completed its production compile/type/static-page build checks.
All 21 schedule states, expressions and timezones match the previous release;
their worker references are now 206. Keepa rolling remains disabled, web
general/receipt pins are 206 and the separate ZFI purchase pin remains 195.
Cloud/local flags and worker Phase 3/Trading settings are preserved. AWS confirmed
web 264 with one COMPLETED deployment, desired/running 1, pending 0 and a healthy
load-balancer target.

### Recovery invocation

Run `40042975-73e2-4904-8002-33ba6f663be2`, ECS task
`616732732e1d4441abf8b930fdce3290`, started December 19 at 1:44 PM PST with
the verified worker 206 digest. It uses one chunk, at most 450 seeds and 1,500
Browse calls, with the existing live scheduler network configuration and a
manual-task allocation of 1 vCPU/4 GiB. Daily scheduled resource allocations are
unchanged. Preflight found no active catalog worker and an unowned catalog lease;
the separate wholesale-email job was left running.

The database guard passed before launch and at worker startup: PostgreSQL up,
approximately 1.64 GiB available RAM, 0.44 GiB free swap and 8.62 GiB free disk.
These metrics establish guard headroom, not a measurement of disk IO budget.

Queue refresh admitted two newly eligible ASINs, taking the cycle to 1,745 total
and 436 remaining. The chunk selected 432 due ASINs; four existing evidence
deferrals retain their gates. Discovery and valid persisted checkpoints are reused.

### Completed search/scoring result

The recovery task stopped at 2:21 PM PST with exit code 0 and released its lease.
All 432 selected ASINs completed. Provider counters record 465 Browse calls,
975 Trading GetItem calls and 360 Trading GetItemShipping calls. No protected
override was used. The worker passed database capacity checks before scoring;
additional bounded status checks also remained above the guard thresholds.
The sourcing-run record is `partial` / `manual_chunk_limit` because the four
retained reviews still count as exceptions; this is not an unhandled worker error.

Normal scoring persisted 119 evaluations, applied duplicate compaction to 28
open rows and created 42 initial listing snapshots. Immediately after compaction
19 rows were open (three Buy Now, 16 Best Offer). These counts include rows
that may still be excluded by current decisions or holds at API presentation.

At 2:22 PM PST the actual server GET/filter path, read locally against production
data, returned HTTP 200 and **28 actionable unique ASINs: three Buy Now and 25
Best Offer**. Snapshot membership matched 18 newly recovered rows and ten older
rows. The one other open recovery row, B07SVNLBY9, was excluded by the existing
listing-action filter. Nine earlier opportunities had also been acted on during
recovery (three purchases, five dismissals, one inventory hold); those decisions
were retained. Subsequent operator decisions change the live count.

The previously omitted MF catalog examples B07TTHZRKX (listing 406699667247,
Buy Now) and B0BQJZ8WCB (listing 236137029107, Best Offer) both passed the final
Buy List filters with fresh listing evidence. The existing offer-history warning
is absent because the account history is fresh.

The full filter audit started with 115 stored open rows: one blocked ASIN was
removed, 11 rows were excluded by listing decisions, 70 by real sales-velocity
holds, four by the configured platform policy and one by availability/source.
No additional presentation exclusion or declined-offer exclusion occurred.
This verifies that stored open-row counts are not the actionable Buy List count.
Local receipt: `tmp/release-2fcc4db/ui-filter-audit.json` (ignored, read-only audit).

### Retained reviews and closing pass

Cycle 218 reached 1,741 completed ASINs of 1,745. Only the same four pre-existing
listing reviews remained; this recovery introduced no new ASIN deferrals:

| ASIN / listing | Evidence still unverified |
| --- | --- |
| B00008KTRS / 137934850367 | Buyer shipping |
| B007V9NHMQ / 860081726504 | Buyer shipping |
| B072JZB85B / 287337174347 | Buyer shipping, currency and Game Name |
| B077ZNDMST / 157982747673 | Game Name |

These reviews do not block other verified listings for the same ASIN. In
particular, B00008KTRS has a different fully evidenced listing on the Buy List.
Review evidence, actual user decisions and physical-condition exclusions were
not overridden.

A separate standard CLI closing pass was launched after the first task stopped
and its lease was released: run `394f4b74-e37f-4dbd-92a2-80df9cd22ac6`, task
`3e5a4ff0e05d4136a5df81160eeefafa`, worker 206, one seed/ten Browse calls maximum
and `--single-chunk`. Preflight verified that cycle 218 was still active with
exactly those four reviews, no running catalog scheduler and an unowned lease.
The normal `catalog_close_review_cycle` path can record completed-with-exceptions
without starting another full cycle.

The closing pass succeeded: cycle 218 became `completed_with_exceptions` at
2:27 PM PST, preserving 1,741 completed ASINs and all four review exceptions.
The task stopped at 2:27 PM with exit code 0, released its lease and made zero
Browse calls. No new coverage cycle was created. Its zero source/opportunity
counts describe the closing pass, not the Buy List. Its `partial` run status
likewise reflects retained review evidence. The previous failed overnight run
remains in history rather than being rewritten as successful.

One Keepa catalog-view statement timeout occurred during queue preparation in
the closing pass. The existing bounded retry recovered, and fresh guard/tiny-read
checks continued to pass; no extra broad recovery or guard change was used.

At the final 2:28 PM PST data/filter check the Buy List returned **21 actionable
rows: one Buy Now and 20 Best Offer**, with no offer-history warning. The change
from the 2:22 snapshot reflects live operational review while recovery finished;
18 new rows passed the earlier verified snapshot. Web revision 264 remained
stable (desired/running 1, pending 0, COMPLETED rollout), and the closing task's
actual digest matched worker 206.

### Verification limits

A post-release browser attempt also failed
at helper startup (`os error 3`, path not found). Authenticated hosted UI validation
remains unavailable; the AWS health and local server-handler data/filter checks
do not substitute for that validation.
