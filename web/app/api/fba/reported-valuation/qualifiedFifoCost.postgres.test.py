"""Disposable PostgreSQL acceptance. Synthetic data only; no network binding."""
import json,subprocess,time
from pathlib import Path
name="mbop-qualified-fifo-synthetic"
root=Path(__file__).resolve().parents[5]
run=subprocess.run(["docker","run","--pull=never","--rm","-d","--name",name,"-e","POSTGRES_HOST_AUTH_METHOD=trust","postgres:17"],capture_output=True,text=True)
if run.returncode: raise RuntimeError(run.stderr)
try:
 for _ in range(30):
  if subprocess.run(["docker","exec",name,"pg_isready","-U","postgres"],capture_output=True).returncode==0:break
  time.sleep(1)
 schema="""create role anon;create role authenticated;create role service_role;
 create table amazon_fba_inventory_snapshots(amazon_fba_inventory_snapshot_id uuid primary key,marketplace_id text,seller_sku text,asin text,fnsku text,captured_at timestamptz,fulfillable_quantity int,total_quantity int);
 create table purchases(purchase_id uuid primary key,order_date date);
 create table purchase_items(item_id uuid primary key,asin text,unit_cost numeric,quantity int,purchase_id uuid);
 create table fba_shipment_items(fba_shipment_item_id uuid primary key,item_id uuid,asin text,seller_sku text,fnsku text,included boolean,unit_cost numeric,received_quantity int,availability_last_checked_at timestamptz,quantity int);
 create table fba_shipment_source_items(source_type text,source_row_id uuid,included boolean,quantity int);
 create table amazon_inventory_cogs_layers(active boolean,seller_sku text,asin text,source_reference_type text,source_reference_id uuid);
 create table amazon_sales_cogs_consumption(source_reference_type text,source_reference_id text,quantity_consumed int);
 create table amazon_merchant_inventory_lots(source_item_id uuid);
 """
 migration=(root/"supabase/migrations/20261228220600_mbop_qualified_fifo_valuation.sql").read_text()
 ids=["00000000-0000-0000-0000-00000000000"+str(i) for i in range(1,4)]
 quote=lambda x:"'"+str(x).replace("'","''")+"'"
 layers=[dict(purchase_item_id=ids[1],receipt_item_id=ids[2],remaining_quantity=3,unit_cost=7,purchase_date="2020-01-01",receipt_observed_at="2020-01-05T00:00:00Z")]
 proof=dict(basis="dated_source_fifo",source_sha256="a"*64,closed=True,net_zero_reclassification_closed=True,return_dispositions_closed=True,opening_units=0,received_units=4,restored_return_units=0,gross_shipped_units=1,removed_units=0,lost_units=0)
 assumptions=["dated_source_fifo","net_zero_reclassification_closed","return_dispositions_closed","no_serial_identity","no_financial_mutation"]
 setup=f"insert into amazon_fba_inventory_snapshots values('{ids[0]}','ATVPDKIKX0DER','fake','fake-asin','fake-fnsku','2020-02-01T00:00:00Z',3,3);insert into purchases values('{ids[0]}','2020-01-01');insert into purchase_items values('{ids[1]}','fake-asin',7,3,'{ids[0]}');insert into fba_shipment_items values('{ids[2]}','{ids[1]}','fake-asin','fake','fake-fnsku',true,7,3,'2020-01-05T00:00:00Z',3);"
 insert="insert into amazon_qualified_fifo_valuations(snapshot_id,seller_sku,asin,fnsku,snapshot_at,quantity,total_cost,basis,source_layers,movement_proof,assumptions,recorded_gross_sales_cogs,modeled_gross_sales_cogs,evidence_sha256) values("+",".join(map(quote,[ids[0],"fake","fake-asin","fake-fnsku","2020-02-01T00:00:00Z",3,21,"dated_source_fifo",json.dumps(layers),json.dumps(proof),json.dumps(assumptions),5,7,"b"*64]))+");"
 def execute(sql,ok=True):
  p=subprocess.run(["docker","exec","-i",name,"psql","-U","postgres","-v","ON_ERROR_STOP=1"],input=sql,text=True,capture_output=True)
  if (p.returncode==0)!=ok:raise AssertionError(p.stdout+p.stderr)
 execute(schema+migration+setup)
 execute("begin;"+insert+"rollback;")
 execute(insert.replace("'21'","'22'"),False)
 execute(insert.replace("2020-01-01", "2020-01-02"),False)
 execute(insert.replace("2020-01-05T00:00:00Z", "2020-01-06T00:00:00Z"),False)
 execute("insert into fba_shipment_source_items values('purchase_item','"+ids[1]+"',true,1);")
 execute(insert,False)
 execute("delete from fba_shipment_source_items;")
 execute("insert into amazon_inventory_cogs_layers values(true,'fake','fake-asin',null,null);")
 execute(insert,False)
 execute("delete from amazon_inventory_cogs_layers;")
 execute(insert)
 execute("do $$begin if not (select current_source_valid from vw_qualified_fifo_valuation_evidence) then raise exception 'initial evidence invalid';end if;end$$;")
 execute("insert into amazon_sales_cogs_consumption values('purchase_item','"+ids[1]+"',1);")
 execute("do $$begin if (select current_source_valid from vw_qualified_fifo_valuation_evidence) then raise exception 'later consumption not withheld';end if;end$$;")
 execute("delete from amazon_sales_cogs_consumption;")
 for change,restore in [
  ("update fba_shipment_items set quantity=4;","update fba_shipment_items set quantity=3;"),
  ("update fba_shipment_items set received_quantity=4;","update fba_shipment_items set received_quantity=3;"),
  ("update fba_shipment_items set quantity=2;","update fba_shipment_items set quantity=3;"),
  ("update fba_shipment_items set quantity=null;","update fba_shipment_items set quantity=3;"),
  ("update amazon_fba_inventory_snapshots set total_quantity=4;","update amazon_fba_inventory_snapshots set total_quantity=3;"),
  ("update amazon_fba_inventory_snapshots set fulfillable_quantity=2;","update amazon_fba_inventory_snapshots set fulfillable_quantity=3;"),
  ("update amazon_fba_inventory_snapshots set fnsku='changed';","update amazon_fba_inventory_snapshots set fnsku='fake-fnsku';"),
  ("update amazon_fba_inventory_snapshots set captured_at='2020-02-02T00:00:00Z';","update amazon_fba_inventory_snapshots set captured_at='2020-02-01T00:00:00Z';"),
  ("update amazon_fba_inventory_snapshots set seller_sku=null;","update amazon_fba_inventory_snapshots set seller_sku='fake';")]:
  execute(change)
  execute("do $$begin if (select current_source_valid from vw_qualified_fifo_valuation_evidence) is distinct from false then raise exception 'drift not withheld';end if;end$$;")
  execute(restore)
 execute("do $$begin if (select current_source_valid from vw_qualified_fifo_valuation_evidence) is distinct from true then raise exception 'restored evidence invalid';end if;end$$;")

 execute(insert,False)
 execute("update amazon_qualified_fifo_valuations set total_cost=22;",False)
 execute("delete from amazon_qualified_fifo_valuations;",False)
 execute("set role authenticated;select * from amazon_qualified_fifo_valuations;",False)
 print("Synthetic PG acceptance passed: valid preview/apply, totals, overlap, replay conflict, immutability, restricted role.")
finally:subprocess.run(["docker","stop",name],capture_output=True)
