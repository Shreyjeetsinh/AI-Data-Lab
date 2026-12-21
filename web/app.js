(()=>{
'use strict';
const $ = id=>document.getElementById(id);
const el = (tag,text,cls)=>{
  const node=document.createElement(tag);
  if(text!==undefined) node.textContent=text;
  if(cls) node.className=cls;
  return node;
};
const button=(label,fn,cls)=>{
  const b=el('button',label,cls);b.type='button';b.onclick=fn;return b;
};
const preview=window.snapshot;
let config,tool,epoch=0,observer,submitted,cache={},clip,job;
const defaults=t=>Object.fromEntries(t.fields.map(([key,,,v])=>[key,v]));
const index=t=>String(t.index).padStart(2,'0');
const group=t=>t.index<=5?'AI engineering':'Data science';
const colors=['#1d4ed8','#c2410c','#6b7280'];
function download(name,content,mime){
  const a=el('a');a.href=URL.createObjectURL(new Blob([content],{type:mime}));
  a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
}
function exportTable(t){
  const quote=v=>{
    let s=String(v);
    if(typeof v==='string' && /^[\s]*[=+\-@]/.test(s) && !/^[+\-]\d+(\.\d+)?%?$/.test(s))s="'"+s;
    return '"'+s.replaceAll('"','""')+'"';
  };
  download(tool.id+'-'+t.title+'.csv',[t.columns,...t.rows].map(row=>row.map(quote).join(',')).join('\r\n'),'text/csv');
}
async function api(key,data,signal){
  const opts=data===undefined?{}:{method:'POST',headers:{'Content-Type':key==='pdf'?'application/pdf':'application/json','X-Lab':'1'},body:key==='pdf'?data:JSON.stringify(data)};
  const r=await fetch('/api/'+key,{...opts,signal});
  if(r.status===401)throw Error('Sign in again to continue.');
  if(!r.headers.get('content-type')?.includes('json'))throw Error('Check the service connection and retry.');
  const json=await r.json();
  if(!r.ok)throw Error(json.error||'Request failed. Please retry.');
  return json;
}
function graph(data){
  const fig=el('figure'),canvas=el('canvas'),tags=el('div',undefined,'tags');
  const labels=data.labels, lines=Object.entries(data.series), caption=el('figcaption');
  for(const [i,[k]] of lines.entries()){
    const tag=el('span',k,'t'+i);tag.prepend(el('span',undefined,'marker'));tags.append(tag);
  }
  canvas.setAttribute('aria-label','Time series. Use left and right arrow keys to inspect data. Values also appear in the table.');
  canvas.tabIndex=0;
  fig.append(tags,canvas,caption);$('result').append(fig);
  let picked=labels.length-1;
  function paint(){
    const width=canvas.clientWidth,height=canvas.clientHeight,dpr=window.devicePixelRatio||1;
    if(!width)return;
    canvas.width=width*dpr;canvas.height=height*dpr;
    const c=canvas.getContext('2d');c.scale(dpr,dpr);
    const all=lines.flatMap(([,a])=>a),min=Math.min(...all),max=Math.max(...all),padding=(max-min)*.09||1;
    const w=width-58,h=height-45,x=i=>48+w*i/(labels.length-1),y=v=>12+h*(max+padding-v)/(max-min+2*padding);
    c.font='11px Inter, sans-serif';c.fillStyle='#5b6270';c.textAlign='right';
    for(let i=0;i<=4;i++){
      const v=min-padding+(max-min+2*padding)*i/4;
      c.strokeStyle='#e5e7eb';c.beginPath();c.moveTo(48,y(v));c.lineTo(width-8,y(v));c.stroke();
      c.fillText(new Intl.NumberFormat('en',{notation:'compact',maximumFractionDigits:1}).format(v),40,y(v)+4);
    }
    const ticks=width<390?2:5;
    for(let i=0;i<=ticks;i++){
      let n=Math.round((labels.length-1)*i/ticks);
      c.textAlign=i===ticks?'right':i===0?'left':'center';
      c.fillText(labels[n].slice(5),x(n),height-7);
    }
    c.beginPath();c.strokeStyle='#9ca3af';c.moveTo(x(picked),10);c.lineTo(x(picked),h+12);c.stroke();
    lines.forEach(([,a],i)=>{
      c.lineWidth=2.25;c.lineJoin='round';c.strokeStyle=colors[i];c.setLineDash(i===1?[6,4]:i===2?[2,3]:[]);
      c.beginPath();a.forEach((v,j)=>c.lineTo(x(j),y(v)));c.stroke();c.setLineDash([]);
      c.beginPath();c.arc(x(picked),y(a[picked]),4,0,Math.PI*2);c.fillStyle=colors[i];c.fill();
    });
    caption.textContent=[labels[picked],...lines.map(([k,a])=>k+' '+a[picked].toFixed(2))].join('   ·   ');
  }
  canvas.onpointermove=e=>{picked=Math.min(labels.length-1,Math.max(0,Math.round((e.offsetX-48)/(canvas.clientWidth-58)*(labels.length-1))));paint();};
  canvas.onkeydown=e=>{
    if(['ArrowRight','ArrowLeft'].includes(e.key)){e.preventDefault();picked=Math.min(labels.length-1,Math.max(0,picked+(e.key==='ArrowRight'?1:-1)));paint();}
  };
  observer=new ResizeObserver(paint);observer.observe(canvas);paint();
}
function replay(r){
  const fig=el('figure'),canvas=el('canvas',undefined,'scene'),cap=el('figcaption'),slide=el('input');
  canvas.width=768;canvas.height=432;canvas.setAttribute('aria-label','Track positions and counting line');
  slide.type='range';slide.min=0;slide.max=r.frames.length-1;slide.value=Math.floor(r.frames.length/2);
  slide.setAttribute('aria-label','Frame position');
  function paint(){
    const c=canvas.getContext('2d');c.setTransform(6,0,0,6,0,0);c.clearRect(0,0,128,72);
    c.fillStyle='#1e3a8a';c.fillRect(r.line-12,0,24,72);
    c.fillStyle='#fbbf24';c.fillRect(r.line,0,.5,72);
    for(const [id,x,y,w,h] of r.frames[slide.value]){
      c.fillStyle='#ffffff';c.fillRect(x-w/2,y-h/2,w,h);c.font='3px Arial';c.fillText('#'+id,x-3,Math.max(4,y-h/2-1));
    }
    cap.textContent='Track reconstruction · '+(slide.value/r.fps).toFixed(2)+' s · '+r.frames[slide.value].length+' visible';
  }
  slide.oninput=paint;
  fig.append(canvas,slide,cap);$('result').append(fig);paint();
}
function grid(t){
  const wrapper=el('section',undefined,'section'),head=el('div',undefined,'bar'),region=el('div',undefined,'scroll');
  region.tabIndex=0;region.setAttribute('role','region');region.setAttribute('aria-label',t.title);
  head.append(el('h3',t.title),button('Save CSV',()=>exportTable(t)));
  const table=el('table',undefined,['library','brief','support'].includes(tool.id)?'words':'');
  const tr=el('tr');t.columns.forEach(k=>tr.append(el('th',k)));table.createTHead().append(tr);
  const body=table.createTBody();let n=0;
  const more=button('Show more rows',add);
  function add(){
    for(const row of t.rows.slice(n,n+50)){
      const line=el('tr');row.forEach(v=>line.append(el('td',v)));body.append(line);
    }
    n+=50;more.hidden=n>=t.rows.length;
  }
  add();region.append(table);wrapper.append(head,region,more);
  if(!t.rows.length)wrapper.append(el('p','No matching rows.'));
  $('result').append(wrapper);
}
function render(r,source){
  observer?.disconnect();
  const result=$('result');result.replaceChildren();
  const top=el('div',undefined,'bar topline'),actions=el('div',undefined,'actions');
  const clean={...r, input_source:source};delete clean.confirm;
  actions.append(button('Save JSON',()=>download(tool.id+'.json',JSON.stringify(clean,null,2),'application/json')));
  if(r.body)actions.append(button('Save text',()=>download(tool.id+'.txt',r.body,'text/plain')));
  top.append(el('h2',r.title),actions);result.append(top);
  const dl=el('dl');
  for(const [k,v] of Object.entries(r.metrics)){const div=el('div');div.append(el('dt',k),el('dd',v));dl.append(div);}
  result.append(dl);
  if(r.chart)graph(r.chart);
  if(r.frames)replay(r);
  if(r.body)result.append(el('div',r.body,'bodytext'));
  result.append(el('p',source+' · '+r.note,'note'));
  if(r.confirm)result.append(button('Confirm return for '+r.metrics.Order,()=>run({...submitted,confirm:r.confirm},source),'primary'),button('Cancel',()=>run({...submitted,message:'Order status',model:false},source)));
  if(tool.id==='support'&&!preview&&!r.confirm){
    result.append(button('Ask about a return',()=>{edit();$('f-message').value='Can I return this order?';}));
  }
  for(const t of r.tables||[])grid(t);
}
async function run(input,source){
  job?.abort();const current=++epoch;job=new AbortController();const controller=job;
  const busy=setTimeout(()=>controller.abort(),90000);
  $('run').disabled=true;$('issue').textContent='';$('status').textContent='Running '+tool.title.toLowerCase()+'…';
  $('result').replaceChildren();
  try{
    const data={...input};
    if(tool.id==='vision'&&clip&&source!=='Sample data')data.frames=await sampleFrames(clip,Number(data.fps),job.signal);
    if(epoch!==current)return;
    const r=preview?preview.results[tool.id]:await api(tool.id,data,job.signal);
    if(epoch!==current)return;
    submitted={...input};delete submitted.confirm;
    if(!preview && source!=='Sample data')cache[tool.id]=submitted;
    $('panel').close();$('status').textContent='';render(r,source);
  }catch(e){
    if(epoch!==current)return;
    const msg=e.name==='AbortError'?'Timed out. Check the service and try again.':e.message;
    $('status').textContent=msg+' ';
    $('status').append(button('Review inputs',edit));
    if($('panel').open){$('issue').textContent=msg;$('issue').scrollIntoView({block:'nearest'});}
  }finally{clearTimeout(busy);if(epoch===current)$('run').disabled=false;}
}
async function sampleFrames(file,rate,signal){
  if(!Number.isInteger(rate)||rate<1||rate>10)throw Error('Choose 1 to 10 samples per second.');
  const v=el('video'),c=el('canvas'),result=[];v.muted=true;v.playsInline=true;c.width=128;c.height=72;
  const ctx=c.getContext('2d',{willReadFrequently:true});
  const wait=name=>new Promise((resolve,reject)=>{
    const id=setTimeout(()=>reject(Error('Video timed out. Try another file.')),7000);
    v['on'+name]=()=>{clearTimeout(id);resolve();};
    v.onerror=()=>{clearTimeout(id);reject(Error('Cannot decode this file. Try a supported MP4 or WebM.'));};
  });
  const url=URL.createObjectURL(file);
  try{
    const ready=wait('loadeddata');v.src=url;await ready;
    for(let i=0;i<120&&i/rate<Math.min(v.duration,12);i++){
      signal.throwIfAborted();
      if(i){const done=wait('seeked');v.currentTime=i/rate;await done;}
      ctx.drawImage(v,0,0,128,72);
      const a=ctx.getImageData(0,0,128,72).data;
      let raw='';for(let j=0;j<a.length;j+=4)raw+=String.fromCharCode((a[j]+2*a[j+1]+a[j+2])>>2);
      result.push(btoa(raw));
    }
    return result;
  }finally{URL.revokeObjectURL(url);}
}
function edit(reset=false){
  if(preview)return;
  const t=tool;
  const fields=$('inputs'),values=reset===true?defaults(t):cache[t.id]||defaults(t);
  fields.replaceChildren();$('formtitle').textContent=t.title;$('issue').textContent='';
  $('run').textContent=t.action;$('reset').textContent=config.orders&&t.id==='support'?'Clear':'Reset sample';
  const hint={library:'Separate passages with blank lines. PDFs must have readable text.',brief:'Separate questions with a semicolon. Search uses your notes only.',
    support:config.orders?'Your login determines which orders you can access.':'Sample orders A1042 (delivered) and A1043 (in transit). Returns persist locally.',
    vision:'Choose a high-contrast video up to 60 MB. Grayscale frames go to the server. Leave empty for a generated scene.',
    churn:'Leave training empty for a synthetic model. Training columns: months,tickets,inactive_days,monthly_fee,annual,churn. Use 0 or 1 for annual and churn.',
    markets:'Fictional prices loaded. Replace with adjusted closes on matching trading dates. No trades are placed.'};
  fields.append(el('p',hint[t.id]||'Edit the example or use your own inputs. Keep any CSV column names in their original order.'));
  for(const [key,label,kind] of t.fields){
    const id='f-'+key;
    const tag=el('label',label);tag.htmlFor=id;fields.append(tag);
    const input=el(['document','area','csv'].includes(kind)?'textarea':'input');
    input.id=id;input.name=key;
    if(kind==='number'){input.type='number';input.step='any';}
    if(kind==='csv')input.className='csv';
    if(kind==='video'){input.type='file';input.accept='video/*';}
    else {input.value=values[key];input.required=key!=='training';}
    if(kind==='document')input.rows=9;
    fields.append(input);
    if(kind==='video'&&clip)fields.append(el('p','Selected clip · '+clip.name,'detail'));
    if(kind==='csv'||kind==='document'){
      const upload=el('input');upload.type='file';upload.setAttribute('aria-label','Import '+label);
      upload.accept=kind==='csv'?'.csv':'.txt,.md,.pdf';
      upload.onchange=async()=>{
        const file=upload.files[0];if(!file)return;
        $('run').disabled=true;$('issue').textContent='Reading file…';
        try{
          const pdf=/\.pdf$/i.test(file.name);
          if(file.size>(pdf?2000000:150000))throw Error('File too large. Use 2 MB or less for PDF and 150 KB for text.');
          input.value=pdf?(await api('pdf',file,AbortSignal.timeout(12000))).text:await file.text();
          $('issue').textContent='';
        }catch(e){$('issue').textContent=e.message;input.value='';}
        finally{$('run').disabled=false;}
      };
      fields.append(upload);
      if(kind==='csv'&&defaults(t)[key])fields.append(button('Save example CSV',()=>download(key+'.csv',defaults(t)[key],'text/csv')));
    }
  }
  if(['library','brief','support'].includes(t.id)){
    if(config.chat){
      const box=el('input');box.type='checkbox';box.name='model';box.checked=false;
      const label=el('label','Use connected model for this run');label.prepend(box);
      fields.append(label,el('p','Shares your question and relevant excerpts or support message with the configured provider.','detail'));
    }else fields.append(el('p','Local mode · No model connected. Uses passage matching, structured rules or intent keywords.','detail'));
  }
  if(!$('panel').open)$('panel').showModal();
}
$('fields').onsubmit=e=>{
  e.preventDefault();
  const input=Object.fromEntries(new FormData(e.target));
  input.model=input.model==='on';
  if(input.video?.size){
    if(input.video.size>60000000){$('issue').textContent='Choose a clip under 60 MB.';return;}
    clip=input.video;
  }
  delete input.video;
  const original=defaults(tool);
  const sample=Object.entries(original).every(([k,v])=>k==='video'||String(v).replaceAll('\r','')===String(input[k]).replaceAll('\r',''));
  const label=tool.id==='support'?(config.orders?'Connected order service':'Sample store'):
    tool.id==='vision'?(clip?'Imported clip':'Generated scene'):sample?'Sample data':'Submitted inputs';
  run(input,label);
};
$('reset').onclick=()=>{if(tool.id==='vision')clip=null;edit(true);};
$('close').onclick=()=>$('panel').close();
$('panel').onclose=()=>{if($('run').disabled)job?.abort();};
$('edit').onclick=()=>edit();
$('about').onclick=()=>$('info').showModal();
function navigate(){
  job?.abort();epoch++;observer?.disconnect();$('run').disabled=false;$('panel').close();
  tool=config.tools.find(t=>t.id===location.hash.slice(1))||config.tools[5];
  $('switch').value=tool.id;
  for(const link of $('list').querySelectorAll('a')){
    if(link.hash==='#'+tool.id)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');
  }
  $('overline').textContent=index(tool)+' / '+group(tool)+(preview?' · Saved sample':'');
  document.title=tool.title+' | AI & Data Lab';
  document.querySelector('h1').textContent=tool.title;
  $('summary').textContent=tool.summary;
  $('edit').hidden=!!preview;
  $('edit').textContent=tool.id==='support'?'Ask a question':'Change inputs';
  $('main').focus({preventScroll:true});window.scrollTo(0,0);
  $('result').replaceChildren();$('status').textContent='';
  if(!preview&&config.orders&&tool.id==='support'){
    $('result').append(el('p','Enter an order number to look up your delivery or request a return.'));return;
  }
  if(!preview&&cache[tool.id] && (!Object.entries(defaults(tool)).every(([key,v])=>cache[tool.id][key]===v)||tool.id==='support')){
    $('result').append(el('p','Your previous inputs are available for review. Run again to refresh the results.'),button('Review inputs',edit));return;
  }
  run(preview?{}:defaults(tool),'Sample data');
}
async function start(){
  config=preview||await api('tools',undefined,AbortSignal.timeout(10000));
  $('mode').textContent=preview?'Saved results · Read only':config.private?'Private workspace':'Local workspace';
  $('help').textContent=preview?'These results were generated by ten Python projects. Switch projects, inspect charts and save results here. Run the bundled server to change inputs or connect services.':
    'Your inputs go to this server for analysis. Order requests and usage totals are saved in SQLite. Input forms remain in this tab until refresh. Model sharing is optional. Connected orders use your signed-in account.';
  for(const t of config.tools){
    if([1,6].includes(t.index))$('list').append(el('h2',group(t)));
    const a=el('a',t.title);a.href='#'+t.id;a.prepend(el('span',index(t)));$('list').append(a);
    const option=el('option',index(t)+'  '+t.title);option.value=t.id;$('switch').append(option);
  }
  $('switch').onchange=e=>location.hash=e.target.value;
  window.onhashchange=navigate;navigate();
}
start().catch(()=>{$('status').textContent='Unable to open the workspace. Check the server and reload.';$('status').append(button('Reload',()=>location.reload()));});

})();
