import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import ts from 'typescript';
let last;
class Command { constructor(input){this.input=input;} }
class Client { async send(command){last=command.input; return {tasks:[{taskArn:'test-task'}]};} }
const api={};
new Function('require','exports',ts.transpileModule(readFileSync(new URL('./_awsScheduler.ts',import.meta.url),'utf8'),{
  compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022},
}).outputText)(name=>{
  if(name==='server-only')return {};
  if(name==='@aws-sdk/client-ecs')return {ECSClient:Client,RunTaskCommand:Command,DescribeTasksCommand:Command};
  throw Error(name);
},api);
const names=['MBOP_SCHEDULER_TASK_DEFINITION','MBOP_MF_RETURNS_TASK_DEFINITION','MBOP_INVENTORY_PLANNING_TASK_DEFINITION'];
const before=Object.fromEntries(names.map(name=>[name,process.env[name]]));
try {
  process.env.MBOP_SCHEDULER_TASK_DEFINITION='mbop-scheduler-task:210';
  process.env.MBOP_MF_RETURNS_TASK_DEFINITION='mbop-scheduler-task:215';
  process.env.MBOP_INVENTORY_PLANNING_TASK_DEFINITION='mbop-scheduler-task:217';
  for(const group of ['dashboard','repricing','fba-inventory-daily']){
    await api.runSchedulerGroupTask({group,source:'test',job:'test'});
    assert.equal(last.taskDefinition,'mbop-scheduler-task:217');
    assert.deepEqual(last.overrides.containerOverrides[0].command,['python','run_all_syncs.py','--group',group]);
  }
  for(const [group,expected] of [['mf-returns',215],['sourcing-catalog',210],['sales-orders',210],['fba',210]]){
    await api.runSchedulerGroupTask({group,source:'test',job:'test'});assert.equal(last.taskDefinition,`mbop-scheduler-task:${expected}`);
  }
  await api.runSchedulerGroupTask({group:'repricing',source:'test',job:'test',taskDefinition:'mbop-scheduler-task:999'});
  assert.equal(last.taskDefinition,'mbop-scheduler-task:999');
  delete process.env.MBOP_INVENTORY_PLANNING_TASK_DEFINITION;
  await api.runSchedulerGroupTask({group:'repricing',source:'test',job:'test'});assert.equal(last.taskDefinition,'mbop-scheduler-task:210');
} finally {for(const [name,value] of Object.entries(before)){if(value===undefined)delete process.env[name];else process.env[name]=value;}}
console.log('Inventory-planning groups use their independent worker; explicit overrides, MF and unrelated task pins are preserved.');
