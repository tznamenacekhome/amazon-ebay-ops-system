"""Demand-only buyer offer evidence, fenced across workers and Pacific days."""
import hashlib
import os
import uuid
from copy import deepcopy


def ensure_history(db):
    """Never turn a failed/partial response into fresh empty history.

    One automatic attempt per Pacific day, including failed attempts. A crashed
    attempt remains unresolved until tomorrow; a busy caller may recheck state.
    """
    app=hashlib.sha256(os.environ['EBAY_CLIENT_ID'].encode()).hexdigest()[:24]
    owner=str(uuid.uuid4())
    state=db.rpc('ebay_offer_history_claim',{'p_app':app,'p_owner':owner}).execute().data
    if state['status']!='claimed':return state
    from sync_ebay_buying_offers import fetch_offers, declined_evidence, unresolved_evidence, observed_offers, get_access_token
    try:
        rows=fetch_offers(get_access_token())
        return db.rpc('ebay_offer_history_finish_observed',dict(p_app=app,p_owner=owner,p_success=True,
            p_declines=declined_evidence(rows),p_unresolved=unresolved_evidence(rows),p_seen=observed_offers(rows),p_error=None)).execute().data
    except Exception as error:
        # Persist only a safe category; provider exception strings can contain URLs.
        try:
            return db.rpc('ebay_offer_history_finish',dict(p_app=app,p_owner=owner,p_success=False,
                p_declines=[],p_unresolved=[],p_error=type(error).__name__)).execute().data
        except Exception:
            return {'status':'unresolved','reason':'offer_history_state_unavailable'}


def demand_history(db, candidate, scored, *, refresh=None):
    """Run after ALL independent purchasing checks and stored holds.

    Retained declines can already rule a candidate out without a refresh. Only
    a potentially actionable Best Offer triggers a best-effort refresh. Failure
    is advisory; retained listing-specific amount limits remain independent.
    """
    if not scored or scored.get('status')!='open' or scored.get('opportunity_type')!='best_offer':
        return None
    try:return (refresh or ensure_history)(db)
    except Exception:return {'status':'unresolved','reason':'offer_history_state_unavailable'}


def annotate_history_warning(scored,state):
    """History refresh failure is advisory, never a global purchasing veto."""
    scored=dict(scored)
    diagnostics=deepcopy(scored.get('matching_diagnostics_json') or {})
    diagnostics['offer_history_warning']={k:state.get(k) for k in ('status','reason','retry_at')}
    diagnostics.pop('offer_history_pending',None)
    diagnostics['businessEligibilityChecks']=[*(check for check in diagnostics.get('businessEligibilityChecks',[]) if check.get('code')!='offer_history'),
        dict(code='offer_history',label='Buyer offer history',actual=None,threshold='recent account history',
             result='warning',blocking=False,explanation='Fresh account history unavailable. Retained prior offers still apply; newer offers may be missing.')]
    # The scorer already owns identity and business eligibility. An account
    # refresh warning must not regenerate or replace that decision or its guard.
    diagnostics['decisionTrace']=[*(row for row in (diagnostics.get('decisionTrace') or []) if row.get('diagnosticKey')!='offer_history_warning'),
        {'stage':'Buyer offer history','diagnosticKey':'offer_history_warning','result':'warning',
         'summary':'Fresh history unavailable; retained listing-specific offer evidence still applies.'}]
    scored['matching_diagnostics_json']=diagnostics
    scored['ai_flags']=[*(flag for flag in (scored.get('ai_flags') or []) if flag not in (
        'Buyer offer history pending verification','Buyer offer history refresh unavailable; recorded offers still apply')),
        'Buyer offer history refresh unavailable; recorded offers still apply']
    return scored
