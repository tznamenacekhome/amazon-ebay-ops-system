-- Extend the existing MBOP resolution vocabulary without changing any row.
-- Keep every deployed reason; the existing transactional RPC uses the new one.
begin;
set local lock_timeout = '5s';
set local statement_timeout = '30s';
alter table public.order_problem_cases
  drop constraint order_problem_cases_resolved_reason_check;
alter table public.order_problem_cases
  add constraint order_problem_cases_resolved_reason_check check (
    resolved_reason is null or resolved_reason in (
      'tracking_resumed', 'delivered', 'received_ok', 'replacement_received',
      'refund_received', 'seller_cancelled_refunded', 'operator_closed',
      'superseded', 'no_refund', 'no_action', 'kept_for_ebay_resale'
    )
  );
commit;
