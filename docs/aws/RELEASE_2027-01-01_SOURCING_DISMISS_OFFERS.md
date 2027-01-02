# Sourcing dismissal and repeat offers ? January 1, 2027

Single-row dismissal now uses the bulk reason picker. Selecting a reason saves
and closes the dialog after success. Notes and ASIN blocking remain available;
matching review controls are removed from this dismissal entry point.

Previously offered listing eligibility now requires a profitable item offer at
least $1.00 above the retained prior-offer floor. The scorer uses Keepa's 90-day
Buy Box average (existing new-price average fallback), existing fee estimates,
full shipping reservation, minimum profit and ROI, and existing offer limits.
The API enforces the same dollar boundary from the persisted
`matching_diagnostics_json.repeat_offer_max_price`. Missing averages and old
scores without this evidence stay hidden until rescored. Existing dismissals,
holds and purchase decisions remain authoritative. No schema migration needed.
The existing USD/non-variation offer-history identity scope is retained.

Deployment requires both web and sourcing scheduler images. Preserve independent
scheduler configurations; update only sourcing schedules and the web's on-demand
sourcing task pin. Do not run broad syncs merely to refresh scores; normal bounded
sourcing cycles populate the new evidence.

Validation: sourcing progressive-batch suite (16 tests), Node offer suppression
suite including $0.99/$1.00 boundary, and TypeScript compile check.
Deployment results are recorded after rollout.
