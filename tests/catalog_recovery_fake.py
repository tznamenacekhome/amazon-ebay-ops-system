"""In-memory Data API double; production persistence is tested separately in PostgreSQL."""
import copy
from types import SimpleNamespace


class Query:
    def __init__(self, db, table):
        self.db,self.table=db,table
        self.filters=[];self.kind='select';self.values=None;self.one=False
    def select(self,*a,**kw):return self
    def eq(self,k,v):self.filters.append(lambda r:r.get(k)==v);return self
    def neq(self,k,v):self.filters.append(lambda r:r.get(k)!=v);return self
    def in_(self,k,vs):self.filters.append(lambda r:r.get(k) in vs);return self
    def filter(self,k,op,v):
        if op!='not.is' or v!='null':raise AssertionError('Unexpected fixture filter')
        col,_,path=k.partition('->')
        self.filters.append(lambda r:(r.get(col) or {}).get(path) is not None)
        return self
    def is_(self,k,v):
        col,_,path=k.partition('->>')
        self.filters.append(lambda r:(r.get(col,{}).get(path) if path else r.get(col)) is None)
        return self
    def order(self,*a,**kw):return self
    def limit(self,*a):return self
    def range(self,*a):return self
    def single(self):self.one=True;return self
    def maybe_single(self):self.one=True;return self
    def upsert(self,values,**kw):self.kind='upsert';self.values=values;return self
    def update(self,values):self.kind='update';self.values=values;return self
    def execute(self):
        rows=self.db.rows.setdefault(self.table,[])
        matched=[r for r in rows if all(f(r) for f in self.filters)]
        if self.kind=='update':
            for r in matched:r.update(copy.deepcopy(self.values))
            self.db.updates.append((self.table,copy.deepcopy(self.values)))
        if self.kind=='upsert':
            vals=self.values if isinstance(self.values,list) else [self.values]
            for v in vals:
                old=next((r for r in rows if r.get('asin')==v.get('asin') and r.get('ebay_item_id')==v.get('ebay_item_id')),None)
                if old:old.update(copy.deepcopy(v))
                else:rows.append(copy.deepcopy(v))
        return SimpleNamespace(data=copy.deepcopy(matched[0] if self.one else matched))


class FakeDB:
    def __init__(self):self.rows={};self.updates=[]
    def table(self,name):return Query(self,name)
    def rpc(self,name,args):
        if name=='catalog_executor_lease':return SimpleNamespace(execute=lambda:SimpleNamespace(data=True))
        if name=='catalog_unresolved_summary':
            rows=[r for r in self.rows.get('sourcing_catalog_listing_work',[]) if r['status']!='resolved' and not r['diagnostics'].get('origin_review')]
            return SimpleNamespace(execute=lambda:SimpleNamespace(data={'total':len(rows)}))
        if name=='catalog_carry_listing_work':
            rows=self.rows['sourcing_catalog_listing_work']
            old=next(r for r in rows if r['cycle_item_id']==args['p_source'] and r['ebay_item_id']==args['p_item'])
            row=next((r for r in rows if r['cycle_item_id']==args['p_target'] and r['ebay_item_id']==args['p_item']),None)
            if row is None:
                row=copy.deepcopy(old);row['cycle_item_id']=args['p_target']
                row['diagnostics']['origin_review']=old['diagnostics'].get('origin_review',args['p_source']+':'+args['p_item'])
                rows.append(row)
            return SimpleNamespace(execute=lambda:SimpleNamespace(data=copy.deepcopy(row)))
        if name=='catalog_reopen_review':
            row=next(r for r in self.rows['sourcing_catalog_listing_work'] if r['cycle_item_id']==args['p_cycle_item'] and r['ebay_item_id']==args['p_item'])
            ok=row['status']=='review' and row['diagnostics'].get('review_scope')==args['p_scope'] and row['diagnostics'].get('review_fingerprint')!=args['p_fingerprint']
            if ok:row.update(status='pending',summary_json=args['p_summary'],query=args['p_query'],attempts=0,next_retry_at=None,
                diagnostics={'classification':'new_material_evidence','review_fingerprint':args['p_fingerprint'],'review_scope':args['p_scope']})
            return SimpleNamespace(execute=lambda:SimpleNamespace(data=ok))
        if name!='catalog_listing_checkpoint':raise AssertionError(name)
        rows=self.rows.setdefault('sourcing_catalog_listing_work',[])
        row=next((r for r in rows if r['cycle_item_id']==args['p_cycle_item'] and r['ebay_item_id']==args['p_item']),None)
        v=args['p_values']
        if row is None:
            row=dict(asin=next((i['asin'] for i in self.rows.get('sourcing_coverage_cycle_items',[]) if i['cycle_item_id']==args['p_cycle_item']),None),cycle_item_id=args['p_cycle_item'],ebay_item_id=args['p_item'],status='pending',attempts=0,next_retry_at=None,diagnostics={})
            rows.append(row)
            row.update({k:v[k] for k in ['query','summary_json']})
        row.update({k:x for k,x in v.items() if k not in ['attempt','summary_json','query']})
        if v.get('attempt'):row['attempts']+=1
        return SimpleNamespace(execute=lambda:SimpleNamespace(data=copy.deepcopy(row)))
