"""Demand-only buyer offer evidence, fenced across workers and Pacific days."""
import hashlib
import os
import uuid


def ensure_history(db):
    """Never turn a failed/partial response into fresh empty history.

    One automatic attempt per Pacific day, including failed attempts. A crashed
    attempt remains unresolved until tomorrow; a busy caller may recheck state.
    """
    app=hashlib.sha256(os.environ['EBAY_CLIENT_ID'].encode()).hexdigest()[:24]
    owner=str(uuid.uuid4())
    state=db.rpc('ebay_offer_history_claim',{'p_app':app,'p_owner':owner}).execute().data
    if state['status']!='claimed':return state
    from sync_ebay_buying_offers import fetch_offers, declined_evidence, unresolved_evidence, get_access_token
    try:
        rows=fetch_offers(get_access_token())
        return db.rpc('ebay_offer_history_finish',dict(p_app=app,p_owner=owner,p_success=True,
            p_declines=declined_evidence(rows),p_unresolved=unresolved_evidence(rows),p_error=None)).execute().data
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
    a potentially actionable Best Offer needs today's account-history evidence.
    """
    if not scored or scored.get('status')!='open' or scored.get('opportunity_type')!='best_offer':
        return None
    try:return (refresh or ensure_history)(db)
    except Exception:return {'status':'unresolved','reason':'offer_history_state_unavailable'}


def defer_opportunity(scored,state):
    from sourcing_decision_trace import enrich_sourcing_diagnostics
    scored=dict(scored,status='rejected',score_reason='Buyer offer history is not verified; retry retained')
    diagnostics=dict(scored.get('matching_diagnostics_json') or {})
    diagnostics['offer_history_pending']={k:state.get(k) for k in ('status','reason','retry_at')}
    diagnostics['businessEligibilityChecks']=[*(diagnostics.get('businessEligibilityChecks') or []),
        dict(code='offer_history',label='Buyer offer history',actual=None,threshold='verified today',
             result='unknown',blocking=True,explanation='Account history unavailable; this is pending evidence, not an empty history.')]
    scored['matching_diagnostics_json']=enrich_sourcing_diagnostics(diagnostics,status='rejected',
        opportunity_type=scored['opportunity_type'],profit=scored.get('profit'),roi_percent=scored.get('roi_percent'))
    diagnostics=scored['matching_diagnostics_json']
    reason={'code':'offer_history_unverified','summary':'Buyer offer history pending verification',
            'category':'evidence','source':'ebay_offer_history','diagnosticKeys':['offer_history_pending']}
    diagnostics['presentationDecision'].update(primaryReason=reason,secondaryReasons=[])
    diagnostics['canonicalDecision'].update(businessEligibility='unknown',
        businessReasons=[{'reasonCode':'offer_history_unverified','result':'unknown','blocking':True}],
        presentationDecision=diagnostics['presentationDecision'])
    scored['ai_flags']=[*(scored.get('ai_flags') or []),'Buyer offer history pending verification']
    return scored
