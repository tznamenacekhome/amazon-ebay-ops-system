type Run = {status:string;next_retry_at?:string|null;paused_resource?:string|null;summary?:Record<string,unknown>};
type Tab = {rows_found:number;summary:Record<string,number>};
type Outcomes = {evaluated:number;newlyPresented:number;businessExcluded:number;nonMatches:number;
  needsReview:number;matchChecksExcluded:number;qualifiedNotPresented:number;reused:number;
  invalid:number;failed:number;pending:number;otherExcluded:number};
export function flipmineOutcomeText(o:Outcomes) {
  const parts=[`${o.evaluated} evaluated`,`${o.newlyPresented} new Buy List opportunities presented`,
    `${o.businessExcluded} excluded for business rules`,`${o.nonMatches} excluded as non-matches`];
  for(const [count,label] of [[o.needsReview,'need matching/condition review'],
    [o.matchChecksExcluded,'excluded for condition/other match checks'],
    [o.qualifiedNotPresented,'qualified but not currently presented'],[o.reused,'previous evaluations reused'],
    [o.invalid,'invalid'],[o.failed,'failed'],[o.pending,'remaining'],[o.otherExcluded,'other exclusions (reason unavailable)']] as const) {
    if(count)parts.push(`${count} ${label}`);
  }
  return parts.join(' · ');
}
export function flipmineStatus(run:Run|null,tabs:Tab[]) {
  const total=tabs.reduce((n,t)=>n+t.rows_found,0);
  const completed=tabs.reduce((n,t)=>n+['evaluated','duplicates','excluded','invalid'].reduce((sum,key)=>sum+(t.summary[key]??0),0),0);
  const remaining=Math.max(total-completed,0);
  const phase=run?.summary?.phase;
  const label=!run?'':run.status==='paused'?(run.paused_resource==='offer_history'?'Paused — buyer offer history unavailable':run.paused_resource==='evidence'?'Paused \u2014 listing evidence unresolved':run.paused_resource==='checkpoint'?'Paused — saved checkpoint':'Paused — eBay API limit reached'):
    run.status==='completed'?(remaining===0?'Complete':'Failed — unresolved work retained'):run.status==='running'?(phase==='resuming'?'Resuming':'Processing'):
    run.status==='evaluated'?'Processing — checking Buy List and Closest Excluded':'Failed — unresolved work retained';
  return {label,total,completed,remaining,nextRetry:run?.next_retry_at??null};
}
export const pacificTime=(value:string)=>new Date(value).toLocaleString('en-US',{timeZone:'America/Los_Angeles',month:'short',day:'numeric',hour:'numeric',minute:'2-digit',second:'2-digit',timeZoneName:'short'});

type RunState = {run_id: string; status: string};

export function flipmineCompletedSinceLastRead(previous: RunState | null | undefined, current: RunState | null, completedDuringRead = false) {
  if (!current || !['completed', 'partial'].includes(current.status)) return false;
  if (completedDuringRead) return true;
  if (previous?.run_id === current.run_id) return previous.status !== current.status;
  // The first status read normally describes an import that finished before this visit.
  return previous !== undefined;
}
