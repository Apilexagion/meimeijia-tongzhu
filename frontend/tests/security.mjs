import assert from 'node:assert/strict';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const root=path.resolve(import.meta.dirname,'..','assets');
const {e,markdown}=await import(pathToFileURL(path.join(root,'ui.js')));
const {api,setSession}=await import(pathToFileURL(path.join(root,'api.js')));
const attacks=['<script>alert(1)</script>','" autofocus onfocus=alert(1) x="',"'><img src=x onerror=alert(1)>",'javascript:alert(1)','[unsafe](javascript:alert(1))','[x](https://example.invalid/?q=" onmouseover=alert(1))'];
for(const input of attacks)assert(!/[<>"']/.test(e(input)));
const result=attacks.map(markdown).join('');
assert(!/<script|<img|<[^>]+\son(?:error|focus|mouseover)\s*=/i.test(result));
assert(!/<a[^>]+href=["']javascript:/i.test(result));
assert.match(markdown('[safe](https://example.invalid/)'),/rel="noopener noreferrer"/);
let expiry=0;
globalThis.CustomEvent=class{constructor(type,init){this.type=type;this.detail=init.detail;}};
globalThis.window={dispatchEvent:()=>expiry++};
let resolveOld, lastCsrf;
globalThis.fetch=async(_url,options)=>{
 if(options.method==='GET')return new Promise(resolve=>resolveOld=resolve);
 lastCsrf=options.headers['X-CSRF-Token'];return{status:201,ok:true,json:async()=>({id:'created'})};
};
setSession({csrfToken:'old-session'});
const pending=api('/employees').catch(x=>x);
setSession({csrfToken:'new-session'});
resolveOld({status:401,ok:false,json:async()=>({detail:'旧会话已过期'})});
await pending;
await api('/departments',{method:'POST',body:{name:'测试'}});
assert.equal(lastCsrf,'new-session');assert.equal(expiry,0);
setSession(null);
console.log('HTML/Markdown转义与旧请求不清新会话：通过');

// Exercise the real page modules and bindForm handler with only the DOM surface
// they need. A deferred fetch makes page/modal replacement occur before reply.
const {renderKnowledge}=await import(pathToFileURL(path.join(root,'knowledge.js')));
const {createAccount,renderHR}=await import(pathToFileURL(path.join(root,'hr.js')));
const originalGlobals={FormData:globalThis.FormData,document:globalThis.document,
 window:globalThis.window,fetch:globalThis.fetch,setTimeout:globalThis.setTimeout};
const response=(data,status=200)=>({status,ok:status>=200&&status<300,json:async()=>data});
function mockForm(values={}){
 const listeners=new Map(),errors=[],attributes=new Map();
 const submitter={textContent:'保存',value:'submit',disabled:false};
 const cancel={onclick:null};
 const errorBox={set textContent(value){errors.push(value);},setAttribute(){},focus(){}};
 const form={values,dataset:{},listeners,errors,submitter,cancel,
  elements:{namedItem:()=>null},
  addEventListener(name,handler){listeners.set(name,handler);},
  setAttribute(name,value){attributes.set(name,value);},
  removeAttribute(name){attributes.delete(name);},
  querySelector(selector){return selector==='[data-form-error]'?errorBox:selector==='[data-close]'?cancel:null;},
  querySelectorAll(selector){return selector==='button[type=submit]'?[submitter]:[];},
 };
 form.submit=()=>{assert.equal(typeof listeners.get('submit'),'function','real bindForm must register submit');return listeners.get('submit')({preventDefault(){},submitter});};
 return form;
}
function deferredWrites(read){
 const writes=[];let release;
 globalThis.fetch=async(url,options)=>{
  const endpoint=String(url).replace(/^\/api\/v1/,'');
  if(options.method==='GET')return response(read(endpoint));
  writes.push({endpoint,method:options.method,body:JSON.parse(options.body)});
  if(writes.length===1)return new Promise(resolve=>{release=()=>resolve(response({id:'created'},201));});
  return response({id:'created'},201);
 };
 return{writes,release(){assert.equal(typeof release,'function','submit must reach its first write');release();}};
}
const space={id:'space',name:'测试空间',canEdit:true};
const draft={id:'document',spaceId:'space',title:'草稿',markdown:'正文',status:'draft',currentVersion:0,canEdit:true,canSubmit:true};
try{
 globalThis.FormData=class{
  constructor(form){this.values=form.values;}
  get(key){const value=this.values[key];return Array.isArray(value)?value[0]??null:value??null;}
  getAll(key){const value=this.values[key];return value===undefined?[]:Array.isArray(value)?value:[value];}
 };
 // Toast timers must not keep this standalone Node check alive for five seconds.
 globalThis.setTimeout=(...args)=>{const timer=originalGlobals.setTimeout(...args);timer.unref?.();return timer;};
 for(const kind of ['document','space','review']){
  for(const invalidate of [true,false]){
   const name=`${kind}: ${invalidate?'失活回包':'有效页面对照'}`;
   const values={title:'测试草稿',markdown:'安全正文',name:'测试空间',description:'测试',
    readRoles:['admin','employee'],editorRoles:['admin'],reviewerRoles:['admin'],departmentIds:[]};
   const form=mockForm(values),navigation=[],notifications=[];let alive=true,refreshes=0;
   globalThis.window={location:{hash:kind==='document'?'#knowledge/new?spaceId=space':'#knowledge/space/document'}};
   globalThis.document={querySelector(selector){assert.equal(selector,'#toast');return{set textContent(value){notifications.push(value);},classList:{add(){},remove(){}}};}};
   const ctx={user:{role:'admin'},active:()=>alive,show(){},go:target=>navigation.push(target),refresh:async()=>{refreshes++;},
    page:{querySelector:selector=>selector===`#${kind==='document'?'document-form':kind==='space'?'space-form':'edit-document-form'}`?form:null,querySelectorAll:()=>[]}};
   ctx.page.insertAdjacentHTML=()=>{};
   const network=deferredWrites(endpoint=>{
    if(endpoint==='/knowledge/spaces')return{items:[space]};
    if(endpoint==='/departments')return{items:[]};
    if(endpoint==='/knowledge/documents/document')return draft;
    if(endpoint==='/knowledge/documents/document/metadata')return{tags:[],events:[],archived:false};
    if(['/knowledge/documents/document/versions','/knowledge/documents/document/attachments','/knowledge/spaces/space/folders'].includes(endpoint))return{items:[]};
    throw new Error(`unexpected read ${endpoint}`);
   });
   const parts=kind==='document'?['knowledge','new']:kind==='space'?['knowledge','new-space']:['knowledge','space','document'];
   assert.equal(await renderKnowledge(ctx,parts),true,name);
   const pending=form.submit();
   assert.equal(network.writes.length,1,`${name}: first mutation starts before reply`);
   if(invalidate)alive=false;
   network.release();await pending;
   assert.deepEqual(form.errors,[],`${name}: no swallowed handler exception`);
   assert.equal(form.dataset.busy,undefined,`${name}: submit finally restores form`);
   assert.equal(form.submitter.disabled,false,`${name}: submit button restored`);
   assert.equal(network.writes[0].method,kind==='review'?'PATCH':'POST',name);
   assert.equal(network.writes[0].endpoint,kind==='space'?'/knowledge/spaces':kind==='review'?'/knowledge/documents/document':'/knowledge/documents',name);
   if(invalidate){
    assert.deepEqual(navigation,[],`${name}: no stale navigation`);
    assert.equal(refreshes,0,`${name}: no stale refresh`);
    assert.deepEqual(notifications,[],`${name}: no stale toast`);
    assert.equal(network.writes.length,1,`${name}: no follow-up submit-review POST`);
   }else if(kind==='review'){
    assert.equal(network.writes.length,2,name);
    assert.equal(network.writes[1].endpoint,'/knowledge/documents/document/submit-review',name);
    assert.equal(network.writes[1].method,'POST',name);
    assert.equal(refreshes,1,name);assert.equal(notifications.length,1,name);
   }else{
    assert.deepEqual(navigation,[kind==='space'?'knowledge/created':'knowledge/space/created'],name);
    assert.equal(notifications.length,1,name);
   }
  }
 }
 console.log('知识新建文档/空间及保存提交：3 项失活回归与 3 项有效页面对照通过');

 for(const kind of ['account','organization']){
  for(const reopen of [true,false]){
   const name=`${kind}: ${reopen?'旧弹窗回包':'当前弹窗对照'}`;
   const forms=[],notifications=[];let refreshes=0,closes=0,currentForm;
   const dialog={open:false,
    set innerHTML(value){
     assert.match(value,new RegExp(`id="${kind==='account'?'account-form':'organization-form'}"`));
     currentForm=mockForm({username:'qa_new',password:'fixture-password-2026',role:'manager',name:'测试部门'});forms.push(currentForm);
    },
    setAttribute(){},showModal(){this.open=true;},close(){this.open=false;closes++;},
    querySelector(selector){return selector===`#${kind==='account'?'account-form':'organization-form'}`?currentForm:selector==='[data-close]'?{onclick:null}:null;},
   };
   globalThis.document={querySelector(selector){if(selector==='#dialog')return dialog;assert.equal(selector,'#toast');return{set textContent(value){notifications.push(value);},classList:{add(){},remove(){}}};}};
   const controls={'[data-action="add-department"]':{onclick:null},'[data-action="add-position"]':{onclick:null}};
   const ctx={user:{role:'admin'},active:()=>true,show(){},refresh:async()=>{refreshes++;},page:{querySelector:selector=>controls[selector]||null}};
   const network=deferredWrites(endpoint=>{assert(['/departments','/positions'].includes(endpoint));return{items:[]};});
   if(kind==='organization')assert.equal(await renderHR(ctx,['organization']),true);
   const open=()=>kind==='account'?createAccount(ctx):controls['[data-action="add-department"]'].onclick();
   open();const originalForm=currentForm;const pending=originalForm.submit();
   assert.equal(network.writes.length,1,`${name}: first mutation starts before reply`);
   if(reopen){originalForm.cancel.onclick();open();assert.notEqual(currentForm,originalForm,`${name}: replacement has a different form identity`);}
   const beforeReplyCloses=closes;network.release();await pending;
   assert.deepEqual(originalForm.errors,[],`${name}: no swallowed handler exception`);
   assert.equal(network.writes[0].endpoint,kind==='account'?'/admin/users':'/departments',name);
   if(reopen){
    assert.equal(dialog.open,true,`${name}: replacement dialog stays open`);
    assert.equal(closes,beforeReplyCloses,`${name}: old reply cannot close replacement`);
    assert.equal(refreshes,0,`${name}: old reply cannot refresh replacement`);
    assert.deepEqual(notifications,[],`${name}: old reply cannot toast`);
    assert.equal(forms.length,2,name);
   }else{
    assert.equal(dialog.open,false,name);assert.equal(closes,1,name);
    assert.equal(refreshes,1,name);assert.equal(notifications.length,1,name);
   }
  }
 }
 console.log('账号/组织旧弹窗回包：2 项重开回归与 2 项当前弹窗对照通过');
}finally{
 Object.assign(globalThis,originalGlobals);setSession(null);
}
