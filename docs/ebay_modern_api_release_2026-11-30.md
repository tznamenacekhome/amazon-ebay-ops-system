# eBay operational routing release receipt

Released November 30, 2026, Pacific. Runtime commit:
**`42fd55ea825862fdcdb42e0317a7145bebb815f6`**. Initial implementation commit:
`b4641b53ef74`. The full [assessment and migration roadmap](ebay_modern_api_migration_2026-11-30.md)
contains the dependency inventory, official references, scopes, contracts, quotas,
gaps and May 31, 2027 target. [Machine-readable evidence](ebay_modern_api_release_2026-11-30.json)
records the inspected production state and verification limits.

## Deployment

- Final scheduler: **`mbop-scheduler-task:195`**, image
  `sha256:7cc063a55fd66445f591d87fae631076c50355db5b9d3f66157bef9d15018ea5`.
- Final web: **`mbop-web-task:246`**, image
  `sha256:f4bb9419236619bed22463b2764b03ae793a01e518a94ce82f11772d4ea86233`.
  ECS reached COMPLETED/steady state at **10:03:27 p.m. PST**: desired/running
  1/1, pending zero, active ALB target healthy. The old target was draining normally
  at the evidence snapshot.
- Updated only `mbop-purchase-ingestion-hourly`,
  `mbop-purchase-ingestion-catchup`, `mbop-sourcing-catalog` and
  `mbop-keepa-catalog-priority`; verified all 21 schedules against the baseline.
  The other **17 are unchanged**. Commands, timing and permissions are unchanged.
  Web's existing on-demand purchase pin now references worker 195.
- Worker configurations 190, 193, 194 and 195 were compared: image only differs.
  No running worker was stopped. Intermediate worker194/web245 carried the main
  implementation; worker195/web246 add the verified operational-fairness correction.
- Applied only committed migration
  `20261201050950_mbop_ebay_operational_routing_offer_demand.sql` to verified project
  `froeucjkcepuhgwisped`, after capacity preflight, complete-ledger comparison and
  dry run. All **58 shared migrations** now match. Applied files owned by either
  application were preserved.

## Implemented behavior

Operational listing and image URL lookups prefer Browse; sourcing retains Trading
first. Optional operational work cannot consume the protected reserve and is no
longer blocked by sourcing class shares. The pools remain shared provider pools:
Browse protects **250**, discovery fixed reserve **zero**, and Trading still protects
**500**. Cache TTL, buying rules, provider priorities for sourcing and schedules
are unchanged.

Offer history is demand-triggered after independent purchasing checks, shared and
fenced once per Pacific day. Valid empty, partial, failed and interrupted states
are distinct. Retained declines/unknown offers survive. Unverified Best Offer work
stays pending, cannot become actionable or a completed duplicate, and does not
prevent unrelated Buy Now rows from processing. Existing actionable Best Offers
also have a presentation guard during failed/in-progress history refreshes.

Search query checkpoints and dynamic detail headroom support the zero fixed
discovery reserve. Quota views distinguish observations, ledger reservations,
protected floors, class/operation availability and reset time. Expected availability
capacity pauses have Paused metadata and partial scheduler status, while genuine
failures remain visible.

## Verification

- **244 executed Python checks** passed; 34 opt-in database tests were skipped in
  that run and covered separately where applicable. The final routing follow-up
  also passed 59 targeted tests.
- **56 distinct disposable PostgreSQL acceptance cases** passed: 44 existing
  repaired-path cases and 12 new cases, including concurrency, Pacific-day claims,
  atomic evidence, lease fencing, valid empty history, cache invalidation, rollout
  adoption and nonessential operational reserve protection.
- **174 tests passed inside the final Linux worker image with networking disabled**.
- Six relevant web assertion files, TypeScript checks and both production Docker
  builds passed. No dependency/lockfile changes were made; existing npm audit
  warnings were not remediated as part of this scoped task.
- The protected public-listing probe used **one Browse call, zero Trading calls**,
  no retries or rate events. It verified required operational text/structured
  fields, price/currency, availability/quantity, contextual shipping and image URL
  metadata. No image bytes were downloaded or analyzed.
- The actual quota and offer-history server read helpers were exercised against
  production Supabase. These are production-backed query checks, **not** an
  authenticated HTTP or browser verification.

The first normal post-release **10 p.m. purchase-ingestion run used worker195** and
completed successfully at **10:01:07 p.m.** with 16 rows updated. Sourcing purchase
matching and the group then completed successfully. The ledger increased by
**one Trading GetOrders call and 15 Browse calls** for buyer ingestion, with no
startup offer-history job. Offer-history consumption remained **74 calls** for
November 30; the strict successful 9:00–9:01 p.m. legacy refresh was adopted by the
new state gate. The unchanged returns/order-problem schedule also completed
normally at 10:00:52 p.m. No marketplace return actions were initiated.

This is a bounded first-run observation, not a full sourcing-cycle throughput
comparison. The estimated daily history savings of 68–126 calls and maximum
1,250 additional detail-accessible Browse calls remain workload-dependent.
The day's metered sourcing calls break down as 1,574 Browse searches, 1,926 Browse
details, 2,662 Trading GetItem and 1,831 GetItemShipping calls. Token/authorization
metadata, seven denied buyer GraphQL reads and one App Insights query were also
used for the assessment; the one-call listing count does not describe all diagnostic traffic.

## Imports and remaining gates

The original **558 pairs are intact and terminal**: 156 evaluated, 397 excluded,
five reused/duplicates, zero pending or failed. Other retained source rows are
unchanged: Sheet2 = 16 evaluated /40 excluded /44 duplicates; Sheet3 = 8 evaluated
/17 excluded. **Sheet4 retains 45 pending rows**, paused with its existing
**December 1 midnight PST** retry checkpoint. The normal saved-checkpoint recovery
schedule remains responsible for it. No source tab was reimported or broadly replayed.

Modern buyer GraphQL reads remain unauthorized: the seven bounded probes returned
FORBIDDEN. Quotas were observable, including 5,000/day for the tested Order/detail
families and 4,000,000/day for buyerNegotiationHistory; quota metadata is not access
approval. Required operator work is separate read-scope authorization/keyset
verification, buyer-case discovery gap resolution, then field/parity and
duplicate-free acceptance before any ingestion cutover. Trading purchase ingestion
and sourcing remain active.

Authenticated browser verification is **unverified**. The browser access host was
unavailable; native Chrome selection then stopped because the tool could not
determine the current URL confidently. No UI policy bypass was attempted. AWS
status/ALB health and production query checks passed, but do not substitute for
opening System Health, Coverage Cycle and Buy List in the authenticated app.

Unrelated checkout changes, including the unapproved original-Xbox policy diff,
were preserved outside the clean deployment checkout. No OAuth/IAM changes,
purchases, bids, offers, new paid services, or new infrastructure were introduced.
