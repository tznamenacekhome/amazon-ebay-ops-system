# Business Rules

## FBA planning age candidate (2026-12-26; release approval pending)

Complete verified US 366-455/456+ split quantities supply the existing oldest
age total once; never add them to an overlapping legacy total. Retain supported
legacy-marketplace totals. Preserve raw source cells and treat missing/partial
age data as unknown, never observed zero. Mixed fresh/old stock retains the
existing oldest-positive age signal, while aged capital counts aged units
only. Price formulas, Informed rules and provider settings are unchanged.
See [implementation and saved-report recovery](fba_inventory_age_normalization_2026-12-26.md).

## December 24 export and return-disposition rules

- Selected FBA/MF exports reuse compatible marketplace/method/condition SKUs
  before generating identifiers. Numeric fallbacks use `FBA-` or `MF-` plus up
  to ten digits. An unresolved FBA mapping requires review; MF derivation may
  choose the uniquely most recently sold FBA SKU as a prefix source. Validate
  known cross-ASIN/method/condition collisions before persisting a new export.
  Saved CSVs and allocation snapshots remain immutable on re-export.
- An explicit local Return Needed disposition may keep the selected item for
  eBay resale. External cases, returns, refunds and replacements block this
  path. It closes the local episode with audit history, selects eBay and sends
  the item to Receiving. It preserves cost, quantity and receipt evidence;
  receipt still requires separate verification. Receiving preserves the saved
  eBay destination. Installing the function does not choose a disposition.

See [release and verification](aws/RELEASE_2026-12-24_REMAINING_WORKFLOWS.md).

Last updated: 2026-12-24

## Cost And Reporting

- Frontend code must never recalculate landed cost.
- Purchase reporting must use backend-provided `vw_purchases_dashboard.unit_cost`.

### Post-purchase combined-order refunds

- For a partial refund on a multi-transaction USD eBay order, allocate the
  refund by merchandise value: unit item price times quantity for each line,
  divided by total merchandise value. Vendor shipping/handling remains in
  acquisition cost but does not determine the refund weights.
- Example: $20 and $30 merchandise lines with a $5 refund receive $2 and $3
  reductions, producing $18 and $27 costs before any retained shipping.
- Divide each adjusted line total by its quantity using existing per-unit
  cent rounding. Reconstructed order totals can differ by cents when a line
  has multiple units; exact order cash reconciliation must use payment facts.
- Recalculate from original transaction facts and the cumulative signed refund,
  not previously adjusted stored costs. Preserve manual unit-cost overrides.
- Refund-bearing orders returned by eBay must not be skipped merely because
  tracking is already present. This does not expand the existing lookup window
  or automatically discover every older post-purchase refund.
- Fully refunded/cancelled order handling and foreign-currency conversion
  remain separate existing paths. Unallocatable refunds must raise for review
  rather than create negative item costs. Rare vendor tax differences are out
  of scope for ZFI Buying under the reseller-permit assumption.
- eBay reward points or payment methods must not reduce inventory cost to zero.
- Single-item partial refunds where the item is kept may reduce purchase item cost.
- Multi-product partial order refunds use the proportional allocation described above; item-specific exceptions still require review.
- Personal purchases and business supplies remain traceable but are excluded from resale reporting through `purchase_items.exclude_from_purchase_reporting`.
- Purchases on or after 2026-05-16 are MBOP-canonical, not spreadsheet-canonical.

## Status Ownership

`purchase_items.current_status` is backend-owned.

Workflow-locked statuses include:

- `cancelled`
- `listed`
- `received`
- `return_opened`
- `return_pending`

Carrier/status syncs must not downgrade workflow-owned statuses.

## Matching And Product Identity

- Video games are platform-specific.
- Never auto-match across systems.
- eBay buyer purchase sync may use eBay Browse item `localizedAspects.Platform`
  to populate `purchase_items.system` when the Trading API order title does not
  include a recognizable platform. This is backend enrichment only; it must not
  override an existing/manual system value.
- ASIN corrections may propagate only to matching normalized title + system rows and must not overwrite a different existing ASIN.
- `purchase_items.amazon_title` stores the matched Amazon/RevSeller title separately from the supplier/eBay title.
- AI-assisted RevSeller matching is allowed only as a same-system, candidate
  selection review over locally ranked RevSeller rows. It must not invent ASINs
  or override platform boundaries, and low-confidence responses must remain
  unmatched for manual review. Scheduled AI review should focus on open
  purchase-work rows and write an auditable diagnostics row for each AI match.
- If a row already has a reviewed ASIN but is missing Amazon metadata, MBOP may
  fill only `purchase_items.amazon_title` and/or `purchase_items.target_price`
  from manual match memory, RevSeller, Amazon listing snapshots, or stored Keepa
  catalog snapshots. This must not change ASIN, system, cost, status, or
  workflow state.
- ASIN is the primary Amazon product identity for MBOP operational inventory. MSKU remains stored for Amazon traceability and InventoryLab/Informed joins.
- Amazon listing/MSKU discovery should use the broadest safe Amazon seller
  listing set available, including inactive merchant listings imported into
  `amazon_skus`, when a workflow needs historical ASIN/MSKU coverage.
- Amazon Listings Restrictions is the authoritative API source for checking
  whether MBOP can currently list an ASIN. Clear `APPROVAL_REQUIRED`,
  `NOT_ELIGIBLE`, or `ASIN_NOT_FOUND` responses may create ASIN-level
  `sourcing_blocked_asins` rows; ambiguous API/auth/rate-limit failures must
  not create blocks.

## Sourcing

- Sourcing opportunities are advisory and must remain separate from Purchases
  until an eBay buyer purchase has been imported and matched.
- Sourcing dismissal feedback may mark specific backend matching assumptions
  as incorrect or confirm all assumptions were correct. This feedback is
  evidence for later deterministic-rule analysis; it must not automatically
  change rules from one response.
- `seller_listing_mismatch` means the title/description/item specifics appeared
  matched, but seller photos or listing inconsistency showed a different
  product, version, region, packaging, or contents. It is exact-listing
  negative evidence and must not broadly poison similar listings by text alone.
- `listing_error` is an operator-facing sourcing dismissal reason for cases
  where the seller's described product and photographed product conflict, such
  as the photo showing a different game than the listing title. It is
  exact-listing negative evidence and should be treated like image-conflict
  identity feedback.
- Sourcing search and scoring must hard-exclude items outside the configured
  item-location countries, currently US only.
- Excluded sourcing keywords, such as Steam, message delivery, DLC, promo, VPN,
  and disc-only signals, must prevent rows from appearing as open opportunities
  even when Best Offer or auction math would otherwise look profitable.
- Sourcing must hard-block eBay results whose meaningful title words have no
  overlap with the Amazon title after removing platform and generic words. A
  shared platform alone, such as Nintendo Wii, is not enough to keep an
  opportunity open.
- Sourcing must hard-block eBay results when known category evidence shows the
  listing is not in the Video Games category.
- Sourcing scoring must consume backend-resolved Amazon platform context from
  first-class seed `system`, then `sourcing_seed_asins.raw_context_json.inferred_system`,
  then title detection. eBay item-specific `Platform` must be used before
  title-only platform detection when available.
- Sourcing must treat explicit structured and textual evidence for accessories,
  merchandise, digital/service items, incomplete products, foreign regions,
  sequel/year conflicts, and edition/version conflicts as backend-owned
  diagnostics and hard blocks where confidence is high.
- Sourcing opportunities are for new-condition Amazon replenishment only. eBay
  structured condition values other than New/Brand New, including Very Good,
  Used, Pre-owned, and Like New, must hard-block presentation. Free-text used
  signals in the eBay title or seller description, such as Used, Pre-owned,
  Like New, or disc condition language, must also hard-block presentation, but
  Very Good is not a standalone free-text block because sellers may use it to
  describe new-item packaging.
- Numeric sourcing identity blocks must be context-aware. Recognized annual or
  installment product numbers may hard-block when the same family conflicts,
  such as `NBA 2K19` vs `NBA 2K26`, `Rock Band 2` vs `Rock Band 3`, or base
  `Rock Band` vs `Rock Band 3`.
- Video-game identity parsing is backend-owned in
  `integrations/video_game_identity.py`. The identity comparator may
  hard-block only high-confidence franchise, core product, installment,
  generation, theme, or material-edition conflicts. Unknown identity and shared
  franchise/platform alone are not positive match evidence.
- Generic eBay Game Name values such as `Game` must not override clearer title,
  item-specific, or description evidence.
- Platform aliases, release years, quantity/lot counts, and included-content
  counts must not create numeric hard blocks. Examples: `Rock Band PlayStation
  3` vs `Rock Band PS3`, `Lot of 2 Rock Band 3`, `Sniper Elite 4 Xbox One
  2017`, and `Minecraft + 3500 Coins`.
- Annual sports/game matching must not treat a release year as a sequel/year
  conflict when the candidate also contains the same game number as the Amazon
  title, such as `Tiger Woods PGA Tour 10` with release year `2009`.
- Possible game-plus-accessory bundles should route to Review instead of being
  blindly hard-blocked unless the listing clearly lacks the game.
- eBay sourcing search uses one approved platform-aware search suffix per ASIN
  and must not add unapproved aliases. DS, original Xbox, and GameCube are not
  searched by the replenishment sourcing workflow. Wii and Wii U are separate
  platforms; a Wii seed must not accept a Wii U eBay result.
- Nintendo 3DS is eligible, but Nintendo DS is not sold through this sourcing
  workflow. Sourcing must hard-block any eBay candidate with Nintendo DS
  platform evidence, including mixed DS/3DS listings.
- Xbox One and Xbox Series X/S physical releases may be cross-generation for
  this workflow. Sourcing matching must not hard-block an otherwise plausible
  candidate solely because one side says Xbox One and the other says Xbox
  Series X/S.
- eBay sourcing search must constrain Browse search to the EBAY_US Video Games
  software category ID `139973`, request up to 200 first-page results, and must
  not paginate beyond that first 200-result page without a future explicit
  design.
- Unknown eBay ZIP shipping estimates may be shown as watch opportunities when
  otherwise plausible, but MBOP must not calculate profit, ROI, offer, or bid
  guidance from assumed free shipping.
- Sourcing display and scoring should trust stored `sourcing_ebay_candidates.shipping_cost`
  as the buyer-ZIP shipping quote even if a later eBay detail/availability
  refresh payload omits `shippingOptions`. Only rows with no stored shipping
  cost and no raw eBay shipping option should be treated as unknown shipping.
- Best Offer guidance subtracts eBay shipping from the landed cap and evaluates
  the item offer against the eBay asking price before shipping. Best Offer caps
  use the lower of stored Keepa 90-day price and current Amazon market price.
  Search prefiltering must use the same rule: minimum acceptable item offer is
  60% of item price (or the configured percentage), plus FULL known shipping
  for profitability. For a $100 item, the floor is $60 with either free or $10
  shipping; the latter requires a profitable landed budget of at least $70.
  If only $60 landed is profitable, reject the $100 + $10 shipping listing.
- Watch replaces ROI Snoozed in the sourcing operator workflow. A watched row
  can return to open Replenishment only when normal scoring passes and either
  the eBay purchase-cost reference falls below the watched baseline or the
  Amazon sale-price/profitability context raises the profitable landed-cost cap.
  Best Offer watch baselines use the suggested item offer before shipping.
- Purchased Pending Match is also used for Best Offers and auction bids made by
  the operator. If no matching eBay purchase appears within 10 days, the
  sourcing matcher moves the row back to Watchlist. Watchlist rows with a recent
  purchased/offer-made action remain eligible for exact eBay purchase matching
  until that 10-day window expires.
- When a sourced opportunity matches an imported eBay purchase, the matcher may
  write sourced ASIN, Amazon title, and target sell price to the matched
  `purchase_items` row. The target sell price is the highest available Last
  Sold, Keepa 90-day, and current Buy Box value.
- Daily sourcing availability cleanup may dismiss open, Watch, and ROI-snoozed
  opportunities as `no_longer_available` when eBay Browse shows the listing is
  ended, sold out, or missing. It must not dismiss Purchased Pending Match rows,
  because those often become unavailable after the operator buys or offers and
  must remain available for purchase matching/enrichment.
- The daily `sourcing-catalog` group also runs an eBay Trading API `GetItem`
  availability fallback after the Browse cleanup. The fallback remains isolated
  from normal Browse-driven cleanup, checks Trading quota before spending calls,
  classifies ambiguous API/auth/rate-limit responses as unknown, and only
  dismisses rows when Trading evidence reliably shows the exact listing ended,
  completed, sold out, or has no purchasable inventory.
- Show every distinct eBay listing/variation that passes matching and business
  rules, grouped by ASIN even after sorting. Sharing an ASIN must never cause
  an opportunity to be hidden or dismissed. Collapse only repeated evaluations
  of the same ASIN/eBay listing/variation. The former ASIN-level cleanup was
  retired December 24, 2026. Its historical actions remain audit evidence, not
  operator rejections. Reconsider those rows only through normal guarded
  evaluation; preserve operator decisions, holds and purchase lifecycle.
- Sourcing seed generation may use the full known Amazon SKU catalog, including
  inactive seller listings, so out-of-stock products with known ASIN/MSKU
  history can still become replenishment candidates. Full-listing sourcing may
  also seed ASINs known only through current stored Keepa snapshots, but not
  snapshots older than 7 days. Keepa snapshots created only because an ASIN was
  discovered as a wholesale match candidate do not establish catalog ownership;
  selected wholesale ASINs enter sourcing only when Amazon confirms an exact
  supplier UPC/EAN match and the selection is compatible and freshly eligible.
  Title-only and title/platform-only wholesale matches remain review evidence
  and must not seed Amazon-to-eBay sourcing.
- ASINs in `sourcing_blocked_asins`, including Amazon restriction blocks, must
  be excluded from sourcing seed generation and from scheduled Keepa
  `catalog_priority` catalog refresh selection.
- ASIN-level blocks also exclude existing buying opportunities from API results
  and their summaries, including unreviewed/open, Watch, and snoozed rows.
  Existing workflow status does not override the block. Buying-related actions
  on stale browser rows must recheck eligibility and reject blocked ASINs.
  Historical records are retained; a failed blocklist lookup must not expose
  potentially blocked buying opportunities.
- Amazon Catalog Items SP-API data may be cached as ASIN-level identity
  evidence for sourcing diagnostics. Page rendering and scoring must use cached
  data only and must not call SP-API live.
- Sales Velocity Too Low dismissals are ASIN-level business suppressions, not
  product identity negatives. They remain active until the ASIN's refreshed
  monthly velocity satisfies the current sourcing velocity threshold.
- A wholesale-selected ASIN may enter the unified sourcing queue only when its
  selected candidate is compatible, shared seller/marketplace `new_new`
  eligibility evidence is eligible and unexpired, the product has no active
  exclusion classification, and the ASIN is not sourcing-blocked. Manual and
  automatic selections use the same gates. Wholesale-only seeds use catalog
  priority and never substitute supplier cost for existing sourcing economics.
- Current shared `new_new` restricted evidence excludes an ASIN from every
  sourcing source. Pending cycle items become ineligible, and unpurchased open
  opportunities are dismissed with retained rows and an idempotent action
  record. Purchased and historical rows are not rewritten.
- Sourcing opportunity Last Sold display is backend-owned. It should use the
  seed's stored sale context when present and otherwise fall back to Amazon
  sales history by ASIN so full-listing candidates do not lose recent sale
  context.
- Daily and on-demand sourcing use the same unified coverage cycle. A cycle
  searches each eligible ASIN at most once before starting a fresh pass, while
  newly eligible ASINs are appended to the active queue. Queue priority is:
  Amazon ASINs sold in the last 90 days, purchased Amazon-bound items not yet
  sent to Amazon, then remaining eligible catalog ASINs.
- Sourcing coverage-cycle ASIN eligibility is limited to video game catalog
  items. Backend seed building should use Keepa product group/category evidence
  and platform/system evidence to exclude books, board games, pet products,
  apparel, music accessories, supplies, and other non-video-game ASINs before
  the queue is persisted.
- Sourcing discovery is quota-driven, not target-count driven. The job should
  spend the available daily eBay Browse budget, subject to any configured
  reserve, and store all qualifying opportunities found. Quota exhaustion or
  quota-reserve stops are normal "Out of quota" outcomes, not failed jobs.
- The daily catalog sourcing runner treats its local Browse call count as a
  checkpoint, not as final quota authority. If the local counter reaches the
  effective budget while eligible ASINs remain, it must refresh live eBay
  Developer Analytics quota and continue when usable `buy.browse` quota remains.
- Coverage-cycle batch membership must not re-present opportunities already
  assigned to prior batches unless the operator action/workflow explicitly
  returns the row to an open sourcing state.
- Closest Excluded review is a quality-control queue for excluded near misses.
  Marking a row valid or confirming exclusion records evidence only; it must
  not purchase, bid, submit offers, message sellers, or reopen historical rows.

- Explicit sourcing dismissals for `incomplete_product` or `packaging_damage`
  suppress the physical eBay listing across duplicate ASIN proposals. They also
  suppress new parent listing IDs with the same ASIN, seller username and exact
  title (case/whitespace normalized). This applies before counts/ranking/limits
  to Catalog and Flipmine Buy List and Closest Excluded. Other sellers, different
  ASINs/titles and ambiguous variation selections must not be inferred equivalent.
  Identity confirmations do not clear these physical condition exclusions;
  dismissed/purchased history remains visible.

## Receiving

- Purchases workflow and receiving workflow are separate.
- Receiving owns physical verification and the transition to `received`.
- Amazon-bound received items require ASIN and sell price.
- eBay-bound received items do not require Amazon title, ASIN, or sell price.
- Return Pending is separate from Return Opened.
- When Receiving discovers a damaged, wrong-condition, wrong-item, packaging,
  or incomplete-item issue, it sets `purchase_items.current_status =
  return_pending` and opens or updates the active Order Problems episode as a
  receiving exception.
- Cancelled items require future refund follow-up.
- `Sourcing false positive` is a receiving outcome for items that MBOP
  presented/matched to an ASIN but later receipt or review proves were not the
  correct product match. It creates high-confidence negative matching evidence
  without automating returns, refunds, messages, or marketplace actions.

## Order Problems And Returns

- Order Problems is the unified queue for delivery problem candidates,
  return-needed items, eBay return/case follow-up, missing-item/replacement
  follow-up, and cancelled/refund confirmation.
- `order_problem_cases` owns the persistent workflow case; `order_problem_events`
  owns the append-only timeline.
- A purchase item may have multiple Order Problems episodes over its lifetime.
  MBOP allows one open episode per purchase item, while closed episodes remain
  as history and must not suppress a later stale-tracking, INR, damaged-item, or
  incomplete-item episode.
- Episodes store `episode_kind`, `episode_sequence`, `opened_reason`,
  `resolved_reason`, `source_artifact_type`, and optional supersession links so
  delivery problems, eBay INR cases, damaged-item returns, and incomplete-item
  returns can be distinguished even when they happen on the same eBay order.
- `Return Pending` means MBOP identified a return need before an eBay return/case
  necessarily exists.
- `Return Opened` means an eBay return/case exists or the operator has marked it
  opened in eBay.
- Stale tracking candidates use a 14-day order-age threshold for `no_tracking`,
  `shipped_no_tracking`, and `awaiting_carrier_scan`, with a 90-day lookback.
  `in_transit` is not stale while carrier ETA is in the future. After an eBay
  ETA passes, a shipment with a usable tracking number is still suppressed from
  Order Problems while carrier activity is current.
- Late-delivery candidates require either no usable tracking number or no
  carrier activity for more than 4 days. Current EasyPost/carrier activity
  overrides an expired eBay ETA for candidate detection.
- Carrier activity showing exception language, including `return_to_sender`,
  `Returned to Sender`, or similar event text, creates a
  `carrier_exception_candidate` even when carrier activity is recent.
- Derived stale/late/carrier candidates should auto-close when the purchase no
  longer matches a candidate rule. If the item later matches a candidate rule
  again, MBOP should create a new episode rather than treating the old resolved
  case as a permanent suppressor.
- The current eBay returns integration is read-only. MBOP may store eBay return
  IDs, inquiry IDs, cancellation IDs, statuses, deadlines, escalation dates,
  refund amounts, action URLs, replacement tracking, and raw payloads, but must
  not create returns, send messages, accept offers, escalate cases, issue
  refunds, or upload files.
- When eBay provides a buyer return label/tracking number, MBOP should track it
  separately from inbound supplier shipments. EasyPost owns return-label carrier
  enrichment. Delivered return tracking should advance the episode to waiting
  for seller/eBay refund, and eBay refund-issued status should advance it to
  refund verification.
- For INR inquiries, eBay search results are not enough. MBOP must read inquiry
  details to capture seller make-it-right dates and seller-provided replacement
  tracking. Those dates display as escalation/action availability in the Order
  Problems Next Action column.
- For missing-item INR inquiries with seller-provided replacement tracking,
  carrier/eBay tracking progress should move the case to replacement-shipped
  follow-up. Delivered replacement tracking should close the case as
  `resolved_received_item` and return the purchase item to `delivered`, leaving
  physical verification to the Receiving workflow.
- If Receiving later finds the delivered item damaged or incomplete and the
  operator opens an eBay return, that return is a new episode. The old closed
  INR inquiry must not close, downgrade, or overwrite the active return episode.
- For multi-item eBay orders, eBay return/inquiry sync should attach order-level
  return data to an already open receiving/return episode for that purchase
  before falling back to generic item selection.
- `Close` means the problem is resolved with no further refund or inventory
  consequence. `Close No Refund` means the problem is closed but value was lost
  or unrecoverable and no refund will be received; it must not move the item
  back into Received, Listed, or Amazon-bound inventory.
- Operator actions in the drawer update MBOP workflow state only. The operator
  performs marketplace actions on ebay.com.
- Partial refunds where the item is kept must not automatically change item cost
  until a controlled cost-adjustment workflow exists.
- The Purchases default list is for open purchase work. It excludes Listed,
  Cancelled, Return Opened, and Return Pending rows; those rows remain available
  through explicit status filters, All Status, and the Order Problems workflow.
- Cancelled/refund-follow-up order-problem actions must preserve
  `purchase_items.current_status = cancelled` so cancelled rows do not reappear
  in Purchases Open Purchase Work.

## Amazon FBA Shipment Prep

- The FBA workflow starts from Received Amazon-bound purchase items.
- The FBA page groups rows by ASIN for InventoryLab export.
- Grouped cost is backend-owned and quantity-weighted.
- Operator-entered shipment ID links included items to FBA shipment rows.
- Included quantities move to `listed`; excluded quantities remain `received`.
- Current non-historical FBA shipment links are valued as `outbound_to_amazon` only for remaining units Amazon has not yet received or made available.
- Amazon Return Recovery rows may enter FBA shipment prep through
  `fba_shipment_source_items` when the operator marks a physically inspected
  item as New and Send to Amazon. They must not be written to `purchases` or
  `purchase_items`.
- Amazon FBA shipment sync stores Amazon inbound status, fulfillment center, carrier ETA when available, received quantity, FBA available quantity, and remaining outbound value on shipment workflow rows.
- FBA prep pricing uses explicit operator refreshes, not page-load marketplace
  calls. The prep table shows Total Cost, Total Sell Value, Total Profit, and
  Total ROI from backend/API values.
- FBA prep Profit/ROI deducts cached Amazon Product Fees. When the operator
  edits a sell price, MBOP reuses cached non-referral fee components and
  recalculates only the referral fee from the cached referral percentage so the
  row updates immediately after save without calling Amazon.
- FBA prep should warn when the saved sell price is below Last Sold, current
  Buy Box, and Keepa 90-day Buy Box average.
- The historical marker `legacy_listed_no_shipment_id` must not create outbound-to-Amazon value.
- Explicitly `listed` legacy purchase-item lots with ASIN, quantity, and cost
  may participate in Amazon sales FIFO COGS allocation even when the original
  supplier was not stored as eBay. This is for old resale inventory sources that
  should not re-enter receiving or open purchase work.

## Amazon Return Recovery

- Amazon customer return, reimbursement, and future removal data must stay in
  Amazon-specific tables.
- Amazon return reason, disposition, and customer comments are evidence only.
  They do not determine final condition or disposition without manual physical
  inspection.
- Observed condition controls the operator workflow. Items observed as New may
  be routed back to Send to Amazon; Used, Damaged, Missing Parts, and Wrong Item
  items must not be sent back to Amazon as New without an explicit future
  review/override workflow.
- Missing Parts and Wrong Item outcomes may move into reimbursement review, but
  MBOP does not infer reimbursement eligibility automatically.
- Seller Central cases are prepared manually. MBOP must not create Amazon cases
  automatically unless a future approved write workflow is designed.
- Customer return and reimbursement report imports run daily through the
  `amazon-return-recovery` scheduler group and may also be run manually on
  demand. Do not schedule unreliable Amazon removal reports while they are
  returning `FATAL` or incomplete identity/LPN evidence.

## Inventory And Valuation

- Current canonical inventory equals current Amazon FBA inventory plus MBOP purchase inventory that has not reached `listed`, plus non-historical MBOP FBA shipment links that are on the way to Amazon.
- Amazon-bound `listed` purchase rows without a current FBA shipment link are historical/sold-through for current inventory purposes; current Amazon inventory is represented by Amazon SP-API snapshots.
- InventoryLab valuation snapshots are legacy opening-balance valuation context for current Amazon FBA inventory.
- MBOP purchase/receiving/FBA workflows own go-forward cost.
- Opening-history boundary adjustments record units sold before MBOP's
  operating-history window and must stay separate from future inventory count or
  discrepancy adjustments.
- The Inventory Source Balance Audit checks that purchase source units equal
  sold units plus active inventory, opening-history boundary units, and explicit
  adjustments. It is a control process for close/tax confidence, not a scheduled
  external-data freshness sync.
- ZFI owns ongoing business-value history. MBOP inventory value rollups may
  still use MBOP outbound shipment cost only for shipment quantities still
  unresolved by Amazon receiving/availability data, and must avoid
  double-counting Amazon-received shipment value.
- InventoryLab valuation files are audit-only and must not overwrite MBOP inventory, costs, shipment rows, or purchase items.
- YNAB business cash belongs in ZFI. MBOP must not reintroduce active YNAB
  category balance or transaction syncs.
- Amazon Finance cash is value that has moved from inventory into Amazon-held cash or Amazon-to-bank in-transit cash.
- Amazon-to-bank in-transit cash includes transfers Amazon still marks
  `Processing`; completed/succeeded transfers are retained only as raw Amazon
  Finance reference context.
- Legacy MBOP business-value snapshots are historical comparison/migration data
  only until cleanup. MBOP dashboard freshness no longer depends on YNAB or
  business-value snapshots.
- Amazon reserved inventory is normal Amazon processing and should not be
  surfaced as an operator problem by itself.
- Amazon listing/catalog issue signals should be ignored when your FBA units are
  still sellable/available for sale.
- Amazon damaged/unsellable units and customer returns returned to the business
  belong in Amazon Return Recovery/removals workflows, not purchase or
  receiving cleanup.
- Amazon receiving shortages, lost units, warehouse damage, and customer returns
  that do not come back to the business belong in a future Amazon Inventory
  Discrepancy workflow.
- Seller Central Account Health and Feedback Manager values are Amazon
  channel-risk signals, not MBOP technical health. Account-health score and
  lifetime feedback rating are manual dashboard snapshots. SP-API
  `GET_SELLER_FEEDBACK_DATA` rows are used only as 1-3 star feedback alerts.

## Repricing Advisor

- The Aged Amazon Inventory Repricing Advisor is manual advice, not an automated repricer.
- Do not write prices to Amazon.
- Do not modify Informed rules, min/max prices, or managed status.
- Use Amazon Inventory Planning age buckets as the preferred active-FBA age source.
- Rows under 90 days old are excluded unless there is an actionable issue.
- Rows with any Informed sales in the last 30 days are excluded from the aged action list.
- FC transfer, inbound movement, future supply, and FC processing are not action issues by themselves.
- Buyable/discoverable Amazon catalog metadata issues are ignored unless inventory becomes suppressed/non-buyable or unsellable.
- Snoozes hide advisory rows from the default queue for 30 days and do not change inventory state.
- Keepa competition data must come from stored snapshots or explicit operator-run scripts, not from page-load token spending.
# Declined buyer offers

Sourcing workspace review contract (2026-09-12): Buy List retains existing buying policy. Business Excluded requires a supported exact product pair plus a recorded failed business gate; identity uncertainty alone does not qualify. Active velocity records without supported pairs remain separately visible. Confirm Match and corrections are evidence-only pending the matching-repair safety gate, and never clear holds or authorize buying. See `sourcing_matching_repair_and_feedback_2026-09-12.md` for the contract and limitations.

Best-offer sourcing opportunities must not be presented when the highest observed
declined USD item offer for that same eBay listing is at or above MBOP's current
maximum profitable item offer. Recomputed ASIN pricing must support a strictly
higher offer before the listing qualifies again. Shipping remains fully included
in profitability, separately from the offer. Pending/countered/expired offers
are not declines. See `DECLINED_EBAY_OFFERS_2026-09-08.md` for rollout and limits.

When eBay returns an actual buyer offer amount but omits its status, retain that
amount separately as unresolved history and apply the same presentation floor.
Never infer a decline from an omitted status. On-demand daily, progressive, and
single-pass sourcing must refresh buyer history before scoring, and fail the run
if that check fails. See `SOURCING_PRIOR_OFFERS_2026-11-01.md`.
