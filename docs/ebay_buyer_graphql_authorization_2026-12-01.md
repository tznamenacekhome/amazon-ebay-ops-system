# Modern buyer GraphQL authorization preparation

December 1, 2026, Pacific. **Preparation complete; application enablement blocked.**
Read with the [November 30 assessment](ebay_modern_api_migration_2026-11-30.md)
and [worker195/web246 deployment receipt](ebay_modern_api_release_2026-11-30.md).

**Support-draft expansion, December 1:** The operator subsequently approved
requesting all twelve identified buyer read scopes, Browse bulk getItems and
Feed API v1/Beta access. The [expanded support draft](ebay_buyer_graphql_support_request_2026-12-01.md)
is still unsubmitted. The six-scope investigation, observed results and local
authorization helper below remain unchanged; the helper must be separately
updated and tested against the agreed scope set before an expanded consent flow.
Drafting the broader request has not enabled access or granted permissions.

## Findings and evidence

- The operator checked the existing Production keyset's OAuth Scopes page and
  reported **no buy.* scopes listed**. This is operator-confirmed portal evidence;
  browser automation could not independently inspect the scope list because its
  access host was unavailable. The open Application Keys window was identified,
  but its key-bearing contents were not captured.
- A read-only AWS preflight verified account `297464765814`, worker195's configured
  eBay secret references, and exact equality of its client ID, secret and refresh
  token with local configuration. Values stayed in memory and were not logged.
- At **08:54 PST**, refreshing the existing grant without a scope parameter
  succeeded, and access-token introspection confirmed active authorization and
  **25 existing scopes**. All six buyer read scopes were absent. No permission,
  secret, keyset, schedule, deployment, quota setting or marketplace record changed.
- One `applicationApiRateLimits` read succeeded without GraphQL errors. No buyer
  data query was repeated without the required grant; the November 30 seven
  FORBIDDEN probes remain the latest actual buyer-access results.

The immediate blocker is **keyset scope availability as well as missing user
consent**. Fresh user consent cannot supply a scope that the application cannot
request. eBay must confirm/enable the buyer read entitlements before reauthorization.
There is no evidence yet that a specific approval program is universally mandatory
for these modern read queries. Published restricted Buy/checkout/REST bidding
approval procedures must not be assumed to apply identically to buyer GraphQL
read migration. The [focused support draft](ebay_buyer_graphql_support_request_2026-12-01.md)
asks eBay to specify that process; it has **not been submitted**.

The [official authorization documentation](https://developer.ebay.com/develop/guides/sell/authorization)
locates assigned scopes under Application Keys / OAuth Scopes and User Tokens /
See all. Scope additions require new consent. Refreshing may retain the original
grant or narrow it; it cannot add permissions. These explain why refresh-only
changes cannot resolve the blocker.

## Minimum new permissions

| Full scope | Bounded target reads | Existing Production keyset |
|---|---|---|
| `https://api.ebay.com/oauth/api_scope/buy.order.read` | orders, ordersByIds, orderLineItemsByIds | Not listed; missing from current grant |
| `https://api.ebay.com/oauth/api_scope/buy.offer.read` | buyerNegotiationHistory | Not listed; missing from current grant |
| `https://api.ebay.com/oauth/api_scope/buy.commitment.read` | itemCommitments | Not listed; missing from current grant |
| `https://api.ebay.com/oauth/api_scope/buy.return.read` | orderReturn | Not listed; missing from current grant |
| `https://api.ebay.com/oauth/api_scope/buy.inquiry.read` | orderInquiry | Not listed; missing from current grant |
| `https://api.ebay.com/oauth/api_scope/buy.cancellation.read` | contractCancellation | Not listed; missing from current grant |

The [published schema](https://developer.ebay.com/develop/api/spec/buy_offer.graphqls)
defines these query authorization alternatives. Request only the `.read` variants.
Some deeper fields have additional read scopes: for example, return refunds and
escalated cases have separate authorization directives. Do not select those fields
or add their scopes implicitly. Query access alone is not full migration parity.

## Actual quota observation

Observed December 1 at 08:54 PST; each is an independent 86,400-second window.
All reset at **December 2, 2026, 00:00 PST**, `2026-12-02T08:00:00Z`.

| Operation | Configured daily limit | Consumed / remaining at observation |
|---|---:|---:|
| orders | 5,000 | 0 / 5,000 |
| ordersByIds | 5,000 | 0 / 5,000 |
| orderLineItemsByIds | 5,000 | 0 / 5,000 |
| itemCommitments | 5,000 | 0 / 5,000 |
| itemCommitmentsByIds | 5,000 | 0 / 5,000 |
| orderReturn | 5,000 | 0 / 5,000 |
| orderInquiry | 5,000 | 0 / 5,000 |
| contractCancellation | 5,000 | 0 / 5,000 |
| buyerNegotiationHistory | 4,000,000 | 0 / 4,000,000 |
| applicationApiRateLimits | 5,000 | 0 / 5,000 before this observation was reflected |

These are provider observations, not current balances or proof of authorized buyer
access. The [official limits](https://developer.ebay.com/develop/api/buy/api_call_limits)
also distinguish per-operation GraphQL limits. No GraphQL quota was added to
Browse/Trading capacity. Diagnostic marketplace traffic this task: **one App Insights
GraphQL quota read; zero buyer GraphQL data, Browse or Trading data reads**. OAuth
refresh/introspection and AWS read-only configuration checks are separate traffic.

## Operator procedure: current required action

1. In the signed-in Developer Portal, open **Developer Technical Support** and
   select the existing MBOP Production application.
2. Submit the [prepared support request](ebay_buyer_graphql_support_request_2026-12-01.md).
   If developer support is not activated, use the portal's account-support path
   to establish eligibility; do not accept a paid plan or create a new keyset
   merely to work around access restrictions.
3. Ask for confirmation that all six exact scopes are assigned and Production
   entitlement is enabled. Recheck **Application Keys → Production → OAuth Scopes**.
4. Return only scope names or support's non-secret instructions. Do not send
   tokens, codes, credentials or callback URLs through chat/tickets.

**Do not start reauthorization yet.** The request is concrete and ready for the
operator to submit; no support message has been sent on the operator's behalf.

## Conditional reauthorization after keyset enablement

The existing manual `integrations/ebay_token_exchange.py` echoes code prefixes and
the token response. `integrations/ebay_refresh_token_test.py` also prints its token
response and requests a narrowed fulfillment scope. **Neither is suitable here.**
They were inspected, not executed or changed. No automated consent/callback or
safe production token-promotion workflow was found in the current integration.

A local-only replacement preparation/staging helper is provided at
[`scripts/ebay_buyer_read_auth.py`](../scripts/ebay_buyer_read_auth.py). It has no
runtime caller, database integration, AWS write, credential-install command or
browser automation. Its new-scope set is limited to the six approved reads.

After eBay enablement:

1. Recheck the local eBay configuration still matches production before preparing
   a new session. Keep the existing AWS secret version and `.env.local` untouched.
   Keep the same production client ID, secret and registered `EBAY_RUNAME`.
   Under **User Tokens → Get a Token via Your Application**, verify the existing
   RuName/accept URL and OAuth mode without changing their configuration. If a
   deployed callback logs query strings or automatically installs tokens, stop
   and address that before consent. The helper itself never persists the callback.
2. Save the available buyer scope names as a local JSON array in
   `tmp/ebay-buyer-read-available-scopes.json` (all six full URLs above).
3. From a real operator PowerShell terminal at the repository root:

   ```powershell
   .\.venv\Scripts\python.exe scripts\ebay_buyer_read_auth.py prepare --available-scopes-file tmp\ebay-buyer-read-available-scopes.json
   ```

   The helper inspects the entire original grant and writes an authorization URL
   file plus a session manifest under ignored `tmp/ebay-buyer-read-auth`. The URL
   requests **the exact union of the original 25 scopes and the six buyer reads**,
   not every scope offered by the portal. Existing seller mutation-capable grants
   are preserved; no new mutation permission is added. The files contain no
   access/refresh token or authorization code. Do not commit local session files.
4. Read the generated URL file and open its link manually. Log into the **same
   business buyer account**, inspect consent, and personally approve only the
   existing permissions plus the six reads. Do not revoke the old grant. Do not
   use a portal shortcut that requests every available new scope.
5. After the redirect, immediately run the staging command using the session path
   returned by prepare:

   ```powershell
   .\.venv\Scripts\python.exe scripts\ebay_buyer_read_auth.py stage --session tmp\ebay-buyer-read-auth\session-<generated>.json
   ```

   Paste the complete callback URL **only into its hidden local prompt**. The
   single-use code expires quickly (normally about five minutes); preparation
   sessions expire after 30 minutes. The helper validates state before exchange,
   marks the session consumed and uses the code only in memory. It never prints
   token responses or embeds credentials in command arguments.
6. The replacement refresh token is staged separately in a new, exclusively
   created **current-Windows-user DPAPI encrypted** `.candidate.dpapi` file.
   There is no plaintext fallback. The helper checks account/application identity,
   the complete scope union, replacement refreshability and continued validity
   of the old grant. Any failure blocks validation; an encrypted candidate may
   remain quarantined for investigation. No `.env` or AWS credential is replaced.
7. Report only the helper's redacted status and staged file path. Keep candidate
   material local. Continue bounded API acceptance below before considering any
   separately reviewed production credential installation.

The procedure cannot guarantee that eBay will preserve an old grant across its
own consent implementation. It avoids revocation/replacement and explicitly
checks the old grant after consent; if that check fails, stop and investigate.
Do not infer preserved access solely from the new token's successful exchange.

## Bounded read acceptance after explicit operator consent

**Not performed: no replacement authorization exists.** All rows below are
pending, not successful empty results. Use the staged candidate in memory without
installing it; one request per operation, page size one, no automatic retries.
At most eight buyer reads when a genuine known cancellation ID exists; otherwise
seven and an explicit cancellation skip. Read quota metadata once and stop on
capacity or authorization failures. Do not invoke mutations or automatic import
entry points.

| Read | Safe sample / required interpretation |
|---|---|
| orders → buyerOrders | One page, recent one-day updated window; validate list/pagination structure. An authorized empty page proves query access, not order-field parity |
| ordersByIds | One retained real Trading buyer order ID; require `OrdersByIdsSuccess` and the matching order; partial/complete-failure unions are unresolved |
| orderLineItemsByIds | One retained real order-line ID; require `OrderLineItemsByIdsSuccess` and exact line identity; do not use transaction ID as a substitute |
| buyerNegotiationHistory | One item bucket with explicit BUYER role, ALL statuses and short activity window; require `BuyerNegotiationHistorySuccess`, itemNegotiations and pagination |
| itemCommitments → buyerItemCommitments | One page in a bounded updated window; validate typed data and pagination. No new commitment may be created to test it |
| orderReturn | One retained actual return ID; require `OrderReturn` and matching returnId; `ReturnNotFoundError` is not a successful known-case retrieval |
| orderInquiry | One retained actual inquiry ID; require `OrderInquirySuccess` with a non-null matching inquiry; not-found and null detail remain unresolved |
| contractCancellation | Only if a genuine retained cancellation ID is available; require `ContractCancellationSuccess` and matching detail. No appropriate ID was established in the previous assessment; do not invent one |

Use the [supported GraphQL endpoint and headers](https://developer.ebay.com/develop/guides/sell/using-ebay-graphql-apis):
`https://graphqlapi.ebay.com/graphql`, Bearer user token, marketplace `EBAY_US`,
JSON POST. Treat every top-level/nested GraphQL error as visible, including errors
alongside data in HTTP 200. Check typed union outcomes independently. Do not
record private response bodies, names, addresses, messages, tokens or identifiers
in the report. Record HTTP/error category, typename, exact-ID comparison booleans,
bounded counts and quota/reset metadata only.

### Existing permission preservation gate

Before any credential promotion, require the new introspected grant to contain
every original scope, exactly the six allowed additions, the same app and account,
and a working refresh. Require the old grant to remain usable. Verify existing
seller fulfillment and commerce identity read permissions with narrowed token
refreshes and, where safe, bounded existing read endpoints. Do not execute the
disabled seller-order purchase writer. Verify one bounded legacy GetOrders read
through MBOP's existing **shared essential quota transport**, without ingestion
or database writes; do not bypass the admission ledger. Preserve sourcing capacity
and stop rather than retest repeatedly if authorization/quota is unavailable.

These post-consent API-preservation checks are **pending**, not claimed from
scope introspection alone. At today's preflight the existing grant remains active
and unchanged; no replacement was installed or legacy consumer disabled.

## Changes, tests and preserved production state

Added only this report, the support draft, sanitized evidence JSON, the manual
staging helper and its focused test file. Existing unrelated checkout edits remain
untouched. No deployment, migration, commit, sourcing run, import, historical
replay or marketplace mutation was performed.

The helper's **17 regression tests passed**, including exact scope union,
keyset-missing refusal before network/URL creation, callback decoding/state,
identity checks, preservation failures, secret-redacted HTTP failures, disabled
redirects, complete simulated staging, old-grant failure, quarantined wrong-account
candidates and real Windows DPAPI encryption of dummy data. No production credential
or token was used in these tests. Live code exchange, candidate refresh and
buyer query acceptance remain untested until operator consent is possible.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_ebay_buyer_read_auth.py -v
```

Trading remains the working buyer-ingestion and sourcing provider. Browse250,
Trading500, dynamic discovery headroom, daily demand-triggered offer refresh,
catalog rollover, failure isolation, Flipmine provenance and receiving/returns/
inventory behavior remain unchanged. No scopes were added, credentials revoked,
or quota allocations modified.

## Recommended next task

First obtain keyset enablement and explicit operator consent, then complete the
bounded read/permission-preservation matrix above. After that, prioritize a
**read-only GraphQL Order shadow adapter** comparing a small retained buyer-order
cohort against Trading, including identity, costs, refunds, tracking and receiving
associations. Require field reconciliation and disposable duplicate-free acceptance
before any purchase-writer cutover. Investigate buyer-case discovery separately;
do not solve it by guessing identifiers or disabling working Post-Order reads.
