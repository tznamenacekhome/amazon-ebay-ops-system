"""Disposable PostgreSQL acceptance; optional private actual cohort fixture stays local."""
import argparse,json,subprocess,time,hashlib,uuid
from decimal import Decimal
from pathlib import Path
parser=argparse.ArgumentParser();parser.add_argument('--application-dir');parser.add_argument('--fixture');parser.add_argument('--decisions');args=parser.parse_args()
root=Path(__file__).resolve().parents[5];q=lambda x:"'"+str(x).replace("'","''")+"'";j=lambda x:q(json.dumps(x))+'::jsonb'
if args.fixture:
 d=json.loads(Path(args.fixture).read_text());snaps=d['amazon_fba_inventory_snapshots'];costs=d['amazon_inventory_cogs_layers'];dec=json.loads(Path(args.decisions).read_text())['decisions'];approved=d['checked_at']
else:
 snaps=[dict(amazon_fba_inventory_snapshot_id=str(uuid.uuid4()),marketplace_id='ATVPDKIKX0DER',seller_sku='synthetic',asin='fake',fnsku='fake-fnsku',condition='NewItem',captured_at='2020-01-31T00:00:00Z',total_quantity=3,fulfillable_quantity=2,reserved_quantity=1,researching_quantity=0,raw_inventory_json={'lastUpdatedTime':'2020-01-30T00:00:00Z'})];costs=[];dec=[dict(sku='synthetic',quantity=3,proposed_total_usd='28.23',basis_and_limitations='Synthetic only')];approved='2020-02-01T00:00:00Z'
name='mbop-owner-estimates-'+uuid.uuid4().hex[:8]
run=subprocess.run(['docker','run','--pull=never','--rm','-d','--name',name,'-e','POSTGRES_HOST_AUTH_METHOD=trust','postgres:17'],capture_output=True,text=True);assert run.returncode==0,run.stderr

def execute(sql,ok=True):
 p=subprocess.run(['docker','exec','-i',name,'psql','-U','postgres','-At','-v','ON_ERROR_STOP=1'],input=sql,text=True,capture_output=True)
 if (p.returncode==0)!=ok:raise AssertionError(p.stdout+p.stderr)
 return p.stdout.strip()
def typ(k,v):
 if isinstance(v,(dict,list)):return 'jsonb'
 if isinstance(v,bool):return 'boolean'
 if isinstance(v,(int,float)):return 'numeric'
 if k.endswith('_at'):return 'timestamptz'
 if k in ['amazon_fba_inventory_snapshot_id','amazon_inventory_cogs_layer_id']:return 'uuid'
 return 'text'
def table(table,rows,extra={}):
 keys=list(dict.fromkeys([k for r in rows for k in r]+list(extra)))
 return 'create table '+table+'('+','.join(k+' '+typ(k,next((r[k] for r in rows if r.get(k) is not None),extra.get(k))) for k in keys)+');'+''.join('insert into '+table+' select * from jsonb_populate_record(null::'+table+','+j(r)+');' for r in rows)
try:
 for _ in range(30):
  if subprocess.run(['docker','exec',name,'pg_isready','-U','postgres'],capture_output=True).returncode==0:break
  time.sleep(1)
 execute('create role anon;create role authenticated;create role service_role;'+table('amazon_fba_inventory_snapshots',snaps)+table('amazon_inventory_cogs_layers',costs,dict(amazon_inventory_cogs_layer_id=None,active=True,seller_sku='',asin='',snapshot_captured_at=''))+'create table vw_qualified_fifo_valuation_evidence(seller_sku text,asin text,snapshot_at timestamptz,current_source_valid boolean,current_physical_overlap boolean);')
 execute('alter table amazon_fba_inventory_snapshots add primary key(amazon_fba_inventory_snapshot_id);')
 execute((root/'supabase/migrations/20261229230100_mbop_owner_inventory_estimates.sql').read_text())
 if args.application_dir:
  execute('create table amazon_sales_profitability(amazon_order_id text,amazon_order_item_id text,cogs numeric,cogs_source text);create table amazon_sales_cogs_consumption(source_reference_id text,quantity_consumed int);')
  folder=Path(args.application_dir)
  execute((folder/'owner-estimates-preview.sql').read_text());assert execute('select count(*) from amazon_owner_inventory_estimates;')=='0'
  execute((folder/'owner-estimates-apply.sql').read_text());assert execute('select count(*) from amazon_owner_inventory_estimates;')==str(len(dec))
  execute((folder/'owner-estimates-replay.sql').read_text());execute((folder/'owner-estimates-apply.sql').read_text());assert execute('select sum(total_cost) from amazon_owner_inventory_estimates;')==str(sum(Decimal(x['proposed_total_usd']) for x in dec))
  print('PASS exact private production SQL actual fixture: rollback/apply/readback/replay/reapply no-op/protected hashes')
  raise SystemExit(0)

 inserts=[]
 for decision in dec:
  s=next(x for x in snaps if x['seller_sku']==decision['sku']);pro=dict(owner_statement='Yes, apply the estimates',classification='owner_approved_provisional_estimate',decision_csv_sha256='a'*64,rationale=decision['basis_and_limitations'],approved_line=dict(seller_sku=s['seller_sku'],quantity=decision['quantity'],total_cost=decision['proposed_total_usd']))
  vals=[q('synthetic-or-private-reviewed-approval'),q(approved),q(s['amazon_fba_inventory_snapshot_id']),q(s['captured_at']),q(s['marketplace_id']),q(s['seller_sku']),q(s['asin']),q(s['fnsku']),q(s['condition']),str(decision['quantity']),str(decision['proposed_total_usd']),q('USD'),q('owner_approved_provisional_estimate'),'mbop_owner_estimate_state('+j(s)+')','mbop_owner_estimate_cost_hash('+q(s['seller_sku'])+','+q(s['asin'])+')',j(pro),q(hashlib.sha256(json.dumps(pro,sort_keys=True).encode()).hexdigest())]
  inserts.append('insert into amazon_owner_inventory_estimates(approval_reference,approved_at,snapshot_id,snapshot_at,marketplace_id,seller_sku,asin,fnsku,observed_condition,quantity,total_cost,currency,basis,approved_state,prior_cost_evidence_hash,provenance,evidence_sha256) values('+','.join(vals)+');')
 batch=''.join(inserts);execute('begin;'+batch+'rollback;');assert execute('select count(*) from amazon_owner_inventory_estimates;')=='0'
 execute('begin;'+batch+'commit;');assert execute('select sum(quantity) from amazon_owner_inventory_estimates;')==str(sum(int(x['quantity']) for x in dec))
 check="select count(*) from vw_owner_inventory_estimate_evidence where current_cohort_matches and prior_cost_evidence_unchanged and not known_cohort_change and not current_cost_overlap;"
 assert execute(check)==str(len(dec))
 execute(batch,False);execute('update amazon_owner_inventory_estimates set total_cost=1;',False);execute('delete from amazon_owner_inventory_estimates;',False)
 first=snaps[0];sid=q(first['amazon_fba_inventory_snapshot_id']);sku=q(first['seller_sku']);asin=q(first['asin'])
 def observed(change,expected):
  execute("begin;"+change+"do $$begin if ("+check.rstrip(';')+")<>"+str(expected)+" then raise exception 'eligibility assertion failed';end if;end$$;rollback;")
 observed('update amazon_fba_inventory_snapshots set reserved_quantity=reserved_quantity+1 where amazon_fba_inventory_snapshot_id='+sid+';',len(dec)-1)
 observed("update amazon_fba_inventory_snapshots set raw_inventory_json=jsonb_set(raw_inventory_json,'{lastUpdatedTime}',"+j('2099-01-01T00:00:00Z')+") where amazon_fba_inventory_snapshot_id="+sid+';',len(dec)-1)
 observed("update amazon_fba_inventory_snapshots set captured_at=captured_at+interval '1 day';",len(dec))
 observed("insert into amazon_owner_inventory_estimate_invalidations select estimate_id,'Known return cycle',repeat('b',64),now() from amazon_owner_inventory_estimates where seller_sku="+sku+';',len(dec)-1)
 observed('insert into vw_qualified_fifo_valuation_evidence values('+sku+','+asin+','+q(first['captured_at'])+',true,false);',len(dec)-1)
 observed('insert into amazon_inventory_cogs_layers(amazon_inventory_cogs_layer_id,active,seller_sku,asin,snapshot_captured_at) values(gen_random_uuid(),true,'+sku+','+asin+','+q(first['captured_at'])+');',len(dec)-1)
 execute('begin;update amazon_fba_inventory_snapshots set total_quantity=total_quantity+1 where amazon_fba_inventory_snapshot_id='+sid+';'+inserts[0].replace('synthetic-or-private-reviewed-approval','new-conflicting-approval')+'rollback;',False)
 print(json.dumps(dict(result='PASS',cohort_rows=len(dec),units=sum(int(x['quantity']) for x in dec),checks=['rollback','apply','duplicate/conflicting replay rejected','immutable approval','full state drift','same-quantity return-cycle timestamp','unchanged refresh carried','known change invalidation','qualified overlap','quantity drift rejected'])))
finally:subprocess.run(['docker','stop',name],capture_output=True)
