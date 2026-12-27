# Keep-for-eBay resolution constraint repair

The operator requested that order `04-15588-38828`, Lego Harry Potter Years 5-7
for Nintendo 3DS, be kept for eBay resale rather than shown as Return Needed.
Verified exact case `5b3068c1-16c0-4d46-adea-a6ebd637fdb9`, item
`85686f12-56b4-4638-8bde-75842647c143` and matching supplier order ID.

The existing deployed transactional action failed with check violation 23514:
`order_problem_cases_resolved_reason_check` did not permit
`kept_for_ebay_resale`. All action writes rolled back. The original isolated
test fixture omitted this production constraint, concealing the mismatch.

New migration `20261227043226_mbop_allow_kept_for_ebay_resale_resolution.sql`
preserves all ten existing reasons and null, adds the action's one reason, and
keeps the constraint validated. A short lock timeout bounds acquisition.
Existing applied migrations and College Planner objects are untouched. The
corrected PostgreSQL fixture includes the original production constraint and
then applies the new migration, exercising the actual RPC and all its guards.
An additional test preserves the complete reason vocabulary and rejects an
invalid reason. No web or scheduler code needs deployment for this schema-only
repair; the deployed action already uses the intended reason.

Apply only after verifying the linked project `froeucjkcepuhgwisped`, complete
shared migration ledger and dry run, and committing the exact migration. Then
retry the guarded action for this exact case, verify its terminal audit event,
closed episode and item's eBay/Receiving destination. Do not mark it received
or listed, modify quantities/cost, or create an eBay listing. The pending FBA
age normalization work is separate and remains unapproved and undeployed.

Execution receipt: pending migration application and action retry.
