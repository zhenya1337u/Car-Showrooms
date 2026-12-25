const progress=document.querySelector('progress'), label=document.querySelector('output');
const set=(text,pct)=>{if(label) label.textContent=text;if(progress) progress.value=pct};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function get(url,expected){
 let last;
 for(let attempt=0;attempt<5;attempt++){
  const ctrl=new AbortController(), timer=setTimeout(()=>ctrl.abort(),120000);
  try{
   const r=await fetch(url,{signal:ctrl.signal,cache:attempt?'reload':'default'});
   if(!r.ok)throw Error('HTTP '+r.status);
   const b=await r.arrayBuffer();
   if(expected!==undefined&&b.byteLength!==expected)throw Error('Incomplete file: '+b.byteLength+'/'+expected);
   return b;
  }catch(e){last=e;if(attempt<4){if(label)label.textContent='Connection interrupted · retry '+(attempt+1)+'/4';await sleep(600*2**attempt)}}
  finally{clearTimeout(timer)}
 }
 throw Error(url.split('/').pop()+' · '+(last?.message||'network error'));
}
async function boot(){
 const m=JSON.parse(new TextDecoder().decode(await get('./manifest.json'))), table={};
 const total=m.files.reduce((a,f)=>a+f.size,0);let done=0,next=0;
 const jobs=m.files.flatMap(f=>f.parts.map((part,i)=>({f,part,i})));
 const chunks=new Map(m.files.map(f=>[f.name,new Array(f.parts.length)]));
 set('Downloading 3D assets · 0%',0);
 async function worker(){
  for(;;){const job=jobs[next++];if(!job)return;
   const data=await get(job.part.url,job.part.size);
   chunks.get(job.f.name)[job.i]=data; done+=data.byteLength;
   const pct=Math.min(100,Math.floor(done/total*100));set('Downloading 3D assets · '+pct+'%',pct);
  }
 }
 await Promise.all([worker(),worker()]);
 for(const f of m.files){const blob=new Blob(chunks.get(f.name),{type:f.mime});if(blob.size!==f.size)throw Error('Incomplete asset '+f.name);table[f.name]=URL.createObjectURL(blob)}
 if(m.kind==='porsche')window.__files=table;else window.__jeskoFiles=table;
 set('Preparing 3D scene…',100);
 await import(m.entry);
}
boot().catch(e=>{console.error(e);set('Connection error · '+e.message,progress?.value||0);const retry=document.createElement('button');retry.type='button';retry.textContent='Retry / Повторить';retry.style.cssText='display:block;margin:16px auto;padding:10px 24px;color:white;background:#2c3038;border:1px solid #ffffff55;cursor:pointer;border-radius:4px';retry.onclick=()=>location.reload();label?.parentElement?.append(retry)});
