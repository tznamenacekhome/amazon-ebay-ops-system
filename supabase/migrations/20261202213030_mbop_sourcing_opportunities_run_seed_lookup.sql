-- MBOP: bound the normal catalog acknowledgement lookup to its run/seed cohort.
-- Approved repair for repeated 57014 timeouts in acknowledge_scored.
-- No rows, policies, grants, functions or purchasing decisions are changed.
-- Fail instead of waiting indefinitely for a write lock or an index build.
SET lock_timeout = '3s';
SET statement_timeout = '60s';

CREATE INDEX IF NOT EXISTS sourcing_opportunities_run_seed_lookup
    ON public.sourcing_opportunities (sourcing_run_id, seed_id, opportunity_id);

RESET lock_timeout;
RESET statement_timeout;
