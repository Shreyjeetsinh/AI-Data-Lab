// DOM contract tests with in-memory nodes. No browser, network or external libraries.
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const file=fs.readFileSync(process.argv[2],'utf8');
const scripts=[...file.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]);
assert.equal(scripts.length,2);
const ids={},links=[];
const noop=()=>{};
class Node {
  constructor(tag){this.tag=tag;this.children=[];this.clientWidth=620;this.clientHeight=240;this.textContent='';this.hidden=false;}
  append(...a){this.children.push(...a);if(this===ids.list)links.push(...a.filter(x=>x.tag==='a'));}
  prepend(...a){this.children.unshift(...a);}
  setAttribute(k,v){this[k]=v;}
  removeAttribute(k){delete this[k];}
  get hash(){return this.href;}
  replaceChildren(){this.children=[];}
  querySelectorAll(k){return links;}
  focus(){}
  getContext(){return new Proxy({},{get:()=>noop});}
  createTHead(){const n=new Node('thead');this.append(n);return n;}
  createTBody(){const n=new Node('tbody');this.append(n);return n;}
  close(){this.open=false;}
  showModal(){this.open=true;}
}
const h1=new Node('h1');
for(const m of file.matchAll(/\bid="([^"]+)"/g))ids[m[1]]=new Node('div');
const document={createElement:t=>new Node(t),getElementById:k=>ids[k],querySelector:()=>h1};
const env={document,window:{scrollTo:noop},location:{hash:''},AbortController,AbortSignal,setTimeout,clearTimeout,
  ResizeObserver:class {observe(){}disconnect(){}},Intl};
vm.createContext(env);
for(const src of scripts)vm.runInContext(src,env);
const data=env.window.snapshot;
assert.equal(links.length,10);
for(const t of data.tools){
  env.location.hash='#'+t.id;
  env.window.onhashchange();
  assert.equal(h1.textContent,t.title);
  assert.equal(ids.status.textContent,'',t.id+' '+ids.status.textContent);
  assert.equal(ids.result.children[0].children[0].textContent,data.results[t.id].title);
  assert.equal(ids.result.children.filter(n=>n.tag==='section').length,(data.results[t.id].tables||[]).length);
  assert.equal(ids.edit.hidden,true);
  assert.equal(links.filter(l=>l['aria-current']).length,1);
  console.log('Sample rendered · '+t.title);
}
// Optional integration mode exercises the same UI handlers against a local test server.
// Supply only a disposable instance with no external integrations.
if(process.argv[3]==='--local'){
  const base='http://127.0.0.1:8176';
  const view={...env,window:{scrollTo:noop},location:{hash:''},fetch:(url,opts)=>fetch(base+url,opts),
    FormData:class{*[Symbol.iterator](){
      for(const n of ids.inputs.children)if(n.name)yield [n.name,n.value];
    }}};
  const waitUntil=async(test)=>{
    for(let i=0;i<400;i++){
      if(test())return;
      await new Promise(r=>setTimeout(r,25));
    }
    throw Error(ids.status.textContent+' '+ids.issue.textContent);
  };
  (async()=>{
    const config=await (await fetch(base+'/api/tools')).json();
    assert.ok(!config.orders&&!config.private&&!config.chat);
    links.length=0;
    vm.createContext(view);
    vm.runInContext(fs.readFileSync('web/app.js','utf8'),view);
    await waitUntil(()=>view.window.onhashchange&&ids.result.children.length);
    for(const t of config.tools){
      view.location.hash='#'+t.id;view.window.onhashchange();
      await waitUntil(()=>ids.result.children.length&&ids.run.disabled===false);
      assert.equal(ids.status.textContent,'');
      ids.edit.onclick();
      assert.ok(ids.panel.open);
      assert.equal(ids.inputs.children.filter(n=>n.name).length,t.fields.length);
      if(t.id==='experiment')ids.inputs.children.find(n=>n.name==='wins_b').value='100';
      ids.fields.onsubmit({target:ids.fields,preventDefault:noop});
      await waitUntil(()=>ids.result.children.length&&ids.run.disabled===false);
      assert.equal(ids.panel.open,false);
      assert.equal(ids.status.textContent,'');
      if(t.id==='experiment')assert.equal(ids.result.children[0].children[0].textContent,'A converts better');
      console.log('Form and API · '+t.title);
    }
  })().catch(e=>{console.error(e);process.exitCode=1;});
}
