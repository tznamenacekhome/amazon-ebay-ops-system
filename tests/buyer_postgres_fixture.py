"""Minimal test-only Supabase-shaped adapter backed by disposable PostgreSQL."""
import json,re,subprocess
from types import SimpleNamespace
DOCKER=['docker','-H','npipe:////./pipe/dockerDesktopLinuxEngine']
def literal(value):
    if value is None:return 'null'
    if isinstance(value,bool):return str(value).lower()
    if isinstance(value,(int,float)):return str(value)
    if isinstance(value,(dict,list)):return "'"+json.dumps(value).replace("'","''")+"'::jsonb"
    return "'"+str(value).replace("'","''")+"'"
def ident(value):
    assert re.fullmatch(r'[a-z_]+',value);return '"'+value+'"'
class Database:
    def __init__(self,container):self.container=container;self.fail_line=None
    def sql(self,sql):
        result=subprocess.run(DOCKER+['exec','-i',self.container,'psql','-U','postgres','-At','-v','ON_ERROR_STOP=1'],input=sql,text=True,capture_output=True,timeout=20)
        if result.returncode:raise RuntimeError(result.stderr)
        return result.stdout.strip()
    def table(self,name):return Query(self,name)
class Query:
    def __init__(self,db,table):self.db=db;self.name=ident(table);self.filters=[];self.mode='select';self.columns='';self.sort='';self.bound=''
    def select(self,columns):self.columns=columns;return self
    def eq(self,key,value):self.filters.append('t.'+ident(key)+'='+literal(value));return self
    def in_(self,key,values):self.filters.append('t.'+ident(key)+' in ('+','.join(map(literal,values))+')' if values else 'false');return self
    def order(self,key,desc=False):self.sort=' order by t.'+ident(key)+(' desc' if desc else ' asc');return self
    def limit(self,n):self.bound=' limit '+str(int(n));return self
    def insert(self,payload):self.mode='insert';self.payload=payload;return self
    def update(self,payload):self.mode='update';self.payload=payload;return self
    def execute(self):
        where=' where '+' and '.join(self.filters) if self.filters else ''
        if self.mode=='select':
            columns='t.*'
            if 'purchases(' in self.columns:columns+=', (select row_to_json(p) from purchases p where p.purchase_id=t.purchase_id) as purchases'
            query=f'select {columns} from {self.name} t{where}{self.sort}{self.bound}'
        elif self.mode=='insert':
            if self.db.fail_line and self.payload.get('supplier_sku')==self.db.fail_line:raise RuntimeError('simulated persistence interruption')
            query=f'insert into {self.name}('+','.join(map(ident,self.payload))+') values('+','.join(map(literal,self.payload.values()))+') returning *'
        else:query=f'update {self.name} t set '+','.join(ident(k)+'='+literal(v) for k,v in self.payload.items())+where+' returning *'
        sql=(f'select coalesce(json_agg(x),\'[]\') from ({query}) x' if self.mode=='select' else f'with x as ({query}) select coalesce(json_agg(x),\'[]\') from x')+';'
        return SimpleNamespace(data=json.loads(self.db.sql(sql)))
