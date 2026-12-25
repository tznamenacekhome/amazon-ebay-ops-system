# AI_README.md

This file tells ChatGPT and Codex what to read first when discussing MBOP.

## Read Order

1. `CURRENT_STATE.md`
2. `DECISIONS.md`
3. `KNOWN_ISSUES.md`
4. `ROADMAP.md`
5. `AGENTS.md`
6. `docs/database_schema.md`
7. `docs/business_rules.md`
8. `docs/backend_architecture.md`
9. `docs/aws/MBOP_AWS_DEPLOYMENT.md`
10. `docs/aws/MBOP_AWS_SCHEDULER_PLAN.md`
11. `docs/aws/MBOP_AWS_OPERATIONS_RUNBOOK.md`
12. `docs/aws/MBOP_SOLO_DEV_WORKFLOW.md`
13. `docs/supabase_capacity.md`
14. `docs/architecture/README.md`
15. `docs/architecture/SYSTEM_BOUNDARIES.md`
16. `docs/architecture/DATA_FLOW.md`
17. `docs/architecture/INTEGRATION_PRINCIPLES.md`
18. `docs/subsystems/matching_engine.md`
19. `docs/subsystems/ebay_draft_pricing.md`



## AWS Context

The authoritative AWS deployment and scheduler docs are under `docs/aws/`.
Read them before discussing cloud deployment, cost, Cognito/ALB auth,
EasyPost webhook routing, EventBridge schedules, ECS task definitions, WAF,
Secrets Manager, or production scheduler telemetry.

Historical AWS planning notes remain in `docs/cloud_deployment_phase1.md`,
`docs/aws_scheduler_task_plan.md`, and
`docs/chatgpt_handoff_to_codex_aws_deployment.md`. Use those only for
background; prefer the `docs/aws/` files for current state and operations.

## Rules

- Supabase is the operational source of truth.
- Python integrations write to Supabase.
- Next.js API routes own backend/business logic.
- React frontend renders backend-provided values.
- Frontend must not talk directly to Supabase.
- Frontend must not recalculate landed cost, inventory value, profitability, workflow status, or dashboard totals.
- Do not infer live operational state from documentation.
- For AWS state, inspect live AWS when current configuration matters; docs are
  an orientation layer, not the source of truth.
- For AWS-hosted web workflows, local builds/dev servers are compile checks
  only. Production behavior must be verified through ECS deployment/status and
  the Cognito-protected app at `https://mbop.midnightblueenterprises.com`.
- For live data, use a future authenticated MBOP AI API only if available.
- Do not expose secrets, tokens, service role keys, raw marketplace payloads, or unrestricted logs.

## Permanent sourcing evaluation policy

Present every qualifying eBay listing/variation, grouped by ASIN. Never reinstate
the retired one-open-opportunity-per-ASIN cleanup. Preserve exact-listing
deduplication and operator/business safeguards. See the
[December 24 release](sourcing_all_listing_options_2026-12-24.md) and current
`AGENTS.md`, `CURRENT_STATE.md`, and `KNOWN_ISSUES.md` before relying on older
sourcing audits or deployment snapshots.

MBOP evaluates textual and structured marketplace evidence only: listing titles,
descriptions, item specifics, identifiers, catalog identity, condition, contents,
purchase unit, price/shipping, availability and the normal purchasing safeguards.

Do not download, inspect or analyze listing photographs for matching, automated
evaluation, development verification or release gates. Do not introduce photo
analysis, visual authentication, photo-derived listing exceptions, or visual
evidence/adjudication infrastructure. Preserve image URLs and normal image
display. The operator personally reviews photographs before purchasing.

A Buy List opportunity passes MBOP's supported automated checks; it is not
physical-product visual authentication or a guaranteed purchasing recommendation.
Preserve operator-entered manual decisions and holds. This policy supersedes
historical reports that required photographic verification.
