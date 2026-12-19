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

Record source commit, task revisions, image digests, AWS health, terminal worker
status, cycle results and actual Buy List filtering after deployment/recovery.
Authenticated browser verification was unavailable during the status audit because
the helper could not start (`os error 3`); retry after release and record the
actual result without substituting local handler checks for hosted UI validation.
