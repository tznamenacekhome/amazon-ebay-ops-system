# Explicit Amazon listing SKU choice — December 20, 2026

The operator selected FBA MSKU `1071454126` for US ASIN `B07XFNRHZX`
(FIFA 20 Legacy Edition Nintendo Switch), after reviewing both New-condition
FBA records. `1071453885` remains an unchanged historical listing. Neither
listing is deleted or reclassified as MF. Amazon reports both inactive.

## Database step

The exact additive schema is
`supabase/migrations/20261220184955_mbop_amazon_listing_sku_preferences.sql`.
It creates an MBOP-owned, server-only, RLS-enabled preference table, keyed by
marketplace, ASIN, fulfillment method and normalized condition. The selected
SKU references an existing listing in that marketplace. No College Planner
object or applied migration is changed.

Verify the linked target is MBOP `froeucjkcepuhgwisped`, reconcile the complete
shared migration ledger, and use the repository's linked workflow:

```powershell
supabase.cmd migration list --linked
supabase.cmd db push --linked --dry-run
supabase.cmd migration list --linked
supabase.cmd db push --linked
```

After migration, the exact guarded data change is
`sql/2026-12-20_select_fifa_20_fba_msku.sql`. It saves only the operator's
explicit choice, confirms the selected US/New/FBA identity, and is idempotent.
The choice lives separately from sync-owned listing observations.

## Application behavior

The shared SKU lookup will honor a saved preference only within its matching
marketplace, ASIN, method and condition. A missing or changed selected listing
must fail explicitly. A preference does not resolve an unknown condition when
the candidate listings span multiple conditions. Other ambiguous identities
remain unresolved. Existing MF identities still take priority for MF exports;
when an MF identity must be derived, the selected FBA SKU yields
`MF-1071454126`. Saved export snapshots remain immutable.

The numeric MF fallback algorithm and identifier lengths are unchanged. No
selector UI, Amazon write, purchase edit, listing completion, inventory movement,
provider sync, quota change or scheduler rollout is included.

## Validation and release

Pending implementation, local validation, linked migration and web rollout.
