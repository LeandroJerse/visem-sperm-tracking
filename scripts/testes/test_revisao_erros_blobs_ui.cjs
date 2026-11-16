// Unit-test the review script with an in-memory DOM, without opening a browser.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const path=process.argv[2];
if(!path)throw Error('Pass the generated index.html');
const html=fs.readFileSync(path,'utf8'),script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
class Element{
 constructor(tag='div'){this.tag=tag;this.value='';this.children=[];this.events={};this.style={};this.files=[];}
 replaceChildren(){this.children=[];if(this.tag==='select')this.value='';}
 append(child){this.children.push(child);if(this.tag==='select'&&this.children.length===1)this.value=child.value;}
 addEventListener(name,fn){this.events[name]=fn;}
 click(){if(this.onclick)this.onclick();}
}
function fixture(storage=new Map(),blocked=false){
 const elements={};for(const m of html.matchAll(/<(\w+)[^>]*\bid="([^"]+)"[^>]*>/g))elements[m[2]]=new Element(m[1]);
 elements.status.value='all';
 const alerts=[],blobs=[];
 const context=vm.createContext({document:{getElementById:id=>elements[id],createElement:tag=>new Element(tag)},
  localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>{if(blocked)throw Error('disabled');storage.set(k,v)}},
  Blob,URL:{createObjectURL:b=>{blobs.push(b);return 'blob:unit-test'},revokeObjectURL:()=>{}},
  alert:v=>alerts.push(v),confirm:()=>true,setTimeout:()=>{},console});
 vm.runInContext(script,context);return {elements,context,alerts,blobs,storage,run:s=>vm.runInContext(s,context)};
}
(async()=>{
 const f=fixture(),e=f.elements,total=f.run('data.cases.length');assert(total>0);
 assert.equal(e.case.children.length,total);assert.equal(e.image.src,'imagens/e0001.png');
 e.reviewer.value='Unit test reviewer';e.reviewer.events.input();
 e.object.value='individual';e.object.events.change();e.issue.value='missing_annotation';e.issue.events.change();
 e.notes.value='Synthetic answer, not a human annotation';e.notes.events.input();
 assert.equal(e.progress.value,1);assert.equal(f.run('current'),'e0001');
 e.next.onclick();assert.notEqual(f.run('current'),'e0001');
 e.participant.value='15';e.participant.onchange();assert(f.run('visible.every(c=>c.participant==="15")'));
 e.participant.value='';e.participant.onchange();e.status.value='complete';e.status.onchange();assert.equal(e.case.children.length,1);
 e.export.onclick();assert.equal(f.blobs.length,1);const exported=JSON.parse(await f.blobs[0].text());
 assert.equal(exported.answers.e0001.object,'individual');assert.equal(exported.reviewer,'Unit test reviewer');
 assert.equal(f.alerts.length,0);
 const bad={...exported,dataset_id:'wrong'};e.import.files=[{text:async()=>JSON.stringify(bad)}];await e.import.onchange();
 assert.equal(f.alerts.length,1);assert.equal(f.run('answers.e0001.object'),'individual');
 const restored=fixture(f.storage);assert.equal(restored.run('answers.e0001.notes'),exported.answers.e0001.notes);
 const imported=fixture();imported.elements.import.files=[{text:async()=>JSON.stringify(exported)}];await imported.elements.import.onchange();
 assert.equal(imported.elements.progress.value,1);assert.equal(imported.alerts.length,0);
 const blocked=fixture(new Map(),true);blocked.elements.reviewer.value='Unit test reviewer';blocked.elements.reviewer.events.input();
 assert.equal(blocked.elements.storage.className,'warning');blocked.elements.export.onclick();assert.equal(blocked.blobs.length,1);
 const end=fixture();end.run("for(const c of data.cases.filter(c=>c.participant==='60'))answers[c.id]={object:'individual',issue:'adequate',notes:''};current=data.cases.at(-1).id");
 end.elements.participant.value='60';end.elements.participant.onchange();assert(end.elements.next.disabled);
 end.elements.pendingNext.onclick();assert.equal(end.elements.participant.value,'');assert.equal(end.elements.status.value,'pending');
 assert(end.run("!complete(answers[current]) && data.cases.find(c=>c.id===current).participant!=='60'"));
 assert.equal(end.run("data.cases.filter(c=>c.participant==='60'&&complete(answers[c.id])).length"),46);
 console.log('PASS: initialization, answer persistence, navigation, filters, export, import rejection, restore, valid import and storage failure. Cases: '+total);
})().catch(e=>{console.error(e);process.exitCode=1});
