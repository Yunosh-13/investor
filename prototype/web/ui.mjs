import {ages,risks,model,modelURL,revision,system,schemaGrammar,newAgent,prepare,closeRow} from './engine.mjs';
const $=id=>document.getElementById(id);
const safe=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=n=>n.toLocaleString('zh-TW',{maximumFractionDigits:2}),pct=n=>(n*100).toFixed(2)+'%';
const colors=['#20715b','#a76a1d','#5557a6','#ad4f6e','#4682a4'];
function plot(canvas,series,low,high){const ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);
 series.forEach((values,k)=>{ctx.strokeStyle=canvas.id==='trend'?'#b1e4b9':colors[k%colors.length];ctx.lineWidth=3;ctx.setLineDash(k>=5?[4+k,4]:[]);ctx.beginPath();values.forEach((v,i)=>{const x=10+i*(w-20)/4,y=h-10-(v-low)*(h-20)/(high-low||1);i?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.stroke()});}
const data=await fetch('./market.json').then(r=>r.json());plot($('trend'),[data.slice(-5).map(d=>d.close)],66,71);
function list(id,values,selected,suffix){$(id).innerHTML=values.map((v,i)=>'<label><input type="checkbox" value="'+i+'" '+(selected(i)?'checked':'')+'>'+v+suffix+'</label>').join('');}
list('ages',ages,i=>i===2,' 歲');list('risks',risks,()=>true,'風險');
const vals=(id,opts)=>[...$(id).querySelectorAll(':checked')].map(x=>opts[+x.value]);
let engine, controller,active=false;
function config(){return vals('ages',ages).flatMap(age=>vals('risks',risks).map(r=>newAgent(age,r)))}
function controls(){const n=config().length;$('go').disabled=active||!n;$('stop').hidden=!active;$('sample').disabled=active||!n;document.querySelectorAll('fieldset').forEach(f=>f.disabled=active);if(!active)$('status').textContent=n?'已選 '+n+' 位，共 '+5*n+' 次決策。':'至少選擇一個客群及一種風險偏好。';}
controls();$('stop').onclick=()=>{controller.abort();$('status').textContent='已要求停止，正在結束目前步驟。'};
let output;
function download(){const url=URL.createObjectURL(new Blob([JSON.stringify({...output,parameters:{initialCash:100000,commissionRate:0.001425,minFee:1,sellTaxRate:0.001,period:['2026-01-02','2026-01-08'],decisionTime:'收盤後',fillPrice:'下一交易日開盤',source:'TWSE STOCK_DAY 0050',modelURL,modelSha256:'74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db',sourceMonths:['202507','202508','202509','202510','202511','202512','202601'].map(m=>'https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY?date='+m+'01&stockNo=0050&response=json')},market:data},null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download=output.id+'.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
function exportCsv(){
 const rows=[['run_id','runtime','age','risk','decision_day','action','quantity','reason','error','execution_day','execution_status','executed_shares','execution_price','fee','tax','cash_at_decision','shares_at_decision','assets_at_decision','equity_weight']];
 for(const a of output.agents)for(const r of a.rows){
  const o=r.order||{},e=r.execution;
  rows.push([output.id,output.runtime,a.age,a.risk,r.day,o.action,o.quantity,o.reason,r.error,e.day,e.status,e.shares,e.price,e.fee,e.tax,r.cash,r.shares,r.assets,r.weight]);
 }
 const encode=v=>{let t=String(v??'');if(typeof v==='string'&&/^[=+@\-]/.test(t))t="'"+t;return '"'+t.replaceAll('"','""')+'"';};
 const url=URL.createObjectURL(new Blob(['\uFEFF',rows.map(r=>r.map(encode).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));
 const link=document.createElement('a');link.href=url;link.download=output.id+'.csv';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function render(run){
 output=run;const all=run.agents.filter(a=>a.rows.length),total=all.reduce((n,a)=>n+a.rows.length,0);
 if(!all.length)return;
 const average=a=>a.rows.reduce((s,r)=>s+r.weight,0)/a.rows.length;
 const name=a=>a.age+'歲／'+a.risk+'風險';
 const failures=all.flatMap(a=>a.rows).filter(r=>r.error).length;
 const overlap=all.every(a=>a.rows.every((r,i)=>all[0].rows[i]&&r.weight===all[0].rows[i].weight));
 const contrasts=[...new Set(all.map(a=>a.age))].map(age=>{const same=all.filter(a=>a.age===age&&a.rows.length===5),l=same.find(a=>a.risk==='低'),h=same.find(a=>a.risk==='高');return l&&h?age+' 歲的高減低平均持股占比差為 '+((average(h)-average(l))*100).toFixed(2)+' 個百分點。':''}).filter(Boolean);
 const records=all.flatMap(a=>a.rows);
 const count=status=>records.filter(r=>r.execution.status===status).length;
 const buys=records.filter(r=>r.order?.action==='buy').length;
 const insufficient=records.filter(r=>r.execution.why==='不足一股含費用').length;
 const summary='共 '+buys+' 筆買進意圖、'+count('主動觀望')+' 筆觀望、'+records.filter(r=>r.order?.action==='sell').length+' 筆賣出意圖。實際成交 '+count('成交')+' 筆。'+(insufficient?insufficient+' 筆買單預算不足以支付一股及手續費。':'')+(count('期間結束未成交')?count('期間結束未成交')+' 筆指令於最後一天提出，期內無法執行。':'');
 $('results').innerHTML='<p class="note">'+summary+'<br>'+safe(run.runtime)+' · '+total+' 筆決策紀錄，'+failures+' 筆輸出缺失。'+safe(contrasts.join(' '))+'</p><div class="scroll"><table><tr><th>客群／風險</th><th>觀察日</th><th>平均持股占比</th><th>買／賣／觀望</th><th>成交</th><th>首次進場日</th><th>未成交／拒單</th><th>末日總資產</th></tr>'+all.map(a=>'<tr><td>'+safe(name(a))+'</td><td>'+a.rows.length+'</td><td>'+pct(average(a))+'</td><td>'+['buy','sell','hold'].map(k=>a.rows.filter(r=>r.order?.action===k).length).join('／')+'</td><td>'+a.fills+'</td><td>'+safe(a.rows.find(r=>r.execution.status==='成交'&&r.order?.action==='buy')?.execution.day??'未進場')+'</td><td>'+a.rows.filter(r=>['未成交','拒單','期間結束未成交'].includes(r.execution.status)).length+'</td><td>'+fmt(a.rows.at(-1).assets)+'</td></tr>').join('')+'</table></div><h3>每日持股占比</h3><div class="legend">縱軸 0–100%　橫軸 1/2、1/5、1/6、1/7、1/8'+(all.length>1&&overlap?'。所選軌跡重合。':'')+'</div><canvas width="600" height="155" id="weights" aria-label="各人物持股占比，詳細值見下方逐日紀錄"></canvas><div class="legend">'+all.map((a,i)=>'<span style="color:'+colors[i%colors.length]+'">━ '+safe(name(a))+'</span>').join('')+'</div><h3>逐日決策與交易核對</h3><select id="inspect" aria-label="選擇代理人">'+all.map((a,i)=>'<option value="'+i+'">'+safe(name(a))+'</option>').join('')+'</select><div id="log"></div><p class="report-actions"><button id="export">下載完整紀錄 JSON</button><button id="csv">下載逐日資料 CSV</button></p>';
 plot($('weights'),all.map(a=>a.rows.map(r=>r.weight)),0,1);
 function inspect(){const a=all[+$('inspect').value];$('log').innerHTML=a.rows.map(r=>{const o=r.order,e=r.execution;return '<div class="log"><strong>'+r.day+'　'+(o?{buy:'買進',sell:'賣出',hold:'觀望'}[o.action]:'決策缺失')+'</strong>　'+(o?.action==='buy'?'上限 '+fmt(o.quantity)+' 元':o?.action==='sell'?'數量 '+safe(o.quantity==='all'?'全部':o.quantity+' 股'):'')+'<br>'+safe(o?.reason||r.error)+'<br>當日收盤：現金 '+fmt(r.cash)+' 元／'+r.shares+' 股／持股占比 '+pct(r.weight)+'。<br>指令結果：'+safe(e.day||'')+' '+safe(e.status)+' '+(e.shares?fmt(e.price)+' 元 × '+e.shares+' 股，費 '+e.fee+' 元、稅 '+e.tax+' 元。':'')+safe(e.why||'')+'<details><summary>查看當時資訊與模型原文</summary><pre>'+safe(JSON.stringify(r.input,null,2))+'\n\n'+safe(r.raw)+'</pre></details></div>'}).join('')}
 $('inspect').onchange=inspect;inspect();$('export').onclick=download;$('csv').onclick=exportCsv;
}
let archive;
$('sample').onclick=async()=>{
 const agents=config(); if(active||!agents.length)return;
 active=true;controls();$('stop').hidden=true;$('status').textContent='載入原始紀錄並重算交易…';
 let status;
 try{
  if(!archive){
   const resp=await fetch('./cohorts.json');
   if(!resp.ok)throw Error('無法讀取研究紀錄');
   archive=await resp.json();
  }
  for(const a of agents){
   const original=archive.agents.find(o=>o.age===a.age&&o.risk===a.risk);
   for(let d=0;d<5;d++){
    const row=prepare(a,data.slice(d,121+d)), stored=original.rows[d];
    if(JSON.stringify(row.input)!==JSON.stringify(stored.input))throw Error('輸入快照與原始紀錄不一致');
    closeRow(a,row,stored.raw,d===4);
   }
  }
  render({...archive,id:'replay-'+Date.now(),sourceRun:archive.id,runtime:'歷史模型決策重播 · llama.cpp b5046',agents});
  status='顯示 '+agents.length+' 位機器人的已保存紀錄。按「開始新模擬」可重新產生決策。';
 }catch(e){status='重播失敗：'+e.message;$('results').textContent='無法載入，請按「查看已保存的五日結果」重試。'}
 finally{active=false;controls();$('status').textContent=status}
};
$('go').onclick=async()=>{
 const agents=config();if(!agents.length||active)return;active=true;controller=new AbortController();const signal=controller.signal;
 controls();$('bar').hidden=false;$('bar').removeAttribute('value');$('results').innerHTML='<div class="empty">準備本機模型，推論後顯示結果。</div>';let status='';
 const run={id:'0050-'+new Date().toISOString().replace(/[:.]/g,'-'),version:'2.0',model,revision,temperature:.4,seed:42,system,grammar:schemaGrammar,runtime:'本機即時推論 · wllama 2.3.7',agents};
 try{
 if(!engine){$('status').textContent='正在載入推論引擎與模型（約 491 MB）…';const {Wllama}=await import('./vendor/wllama.js');
 const next=new Wllama({'single-thread/wllama.wasm':new URL('./vendor/wllama.wasm',location.href).href});
 await next.loadModelFromUrl(modelURL,{n_ctx:4096,n_threads:1,seed:42,signal,progressCallback:({loaded,total})=>{if(!signal.aborted)$('status').textContent='下載模型 '+Math.round(loaded/1e6)+' / '+Math.round(total/1e6)+' MB'}});engine=next;}
 $('results').textContent='模型已載入，正在逐筆執行。';
 const totalDecisions=agents.length*5;
 let done=0;
 $('bar').max=totalDecisions;
 $('bar').value=0;
 for(let d=0;d<5;d++)for(const a of agents){
  signal.throwIfAborted();
  const label=data[120+d].day+'　'+a.age+' 歲／'+a.risk+'風險';
  const row=prepare(a,data.slice(d,121+d));
  const start=Date.now();
  let lastOutput=start;
  let tokens=0;
  function showProgress(){
   if(signal.aborted)return;
   const now=Date.now();
   const elapsed=Math.floor((now-start)/1000);
   const idle=Math.floor((now-lastOutput)/1000);
   const stage=tokens?'本筆已生成 '+tokens+' 個 token':'等待模型輸出第一個 token';
   $('status').textContent=label+'｜已完成 '+done+'/'+totalDecisions+' 筆。';
   $('status').textContent+=' '+stage+'，本筆已等候 '+elapsed+' 秒。'+
    (idle>=60?'已有 '+idle+' 秒未收到新輸出，無法確認運算狀態。可停止後改用免下載重播。':'');
  }
  showProgress();
  const timer=setInterval(showProgress,1000);
  try{
   const raw=await engine.createChatCompletion([
    {role:'system',content:system},{role:'user',content:JSON.stringify(row.input)}
   ],{nPredict:150,sampling:{temp:.4,grammar:schemaGrammar},abortSignal:signal,
    onNewToken(){tokens++;lastOutput=Date.now();showProgress();}
   });
   signal.throwIfAborted();
   closeRow(a,row,raw,d===4);
   done++;
   $('bar').value=done;
  }finally{clearInterval(timer);}
 }status='執行完成。可逐筆查看決策或下載完整結果。';
 }catch(e){status=signal.aborted?'已停止；已完成的決策可下載。':'執行中斷：'+e.message+'。可重試或開啟已執行的五日實驗。';run.error=status;}
 finally{active=false;$('bar').hidden=true;controls();$('status').textContent=status;if(agents.some(a=>a.rows.length))render(run);else $('results').innerHTML='<div class="empty">本次未產生模型紀錄。</div>'}
};

$('ages').onchange=$('risks').onchange=()=>{
 controls();
 if(!config().length){
  $('results').textContent='請至少選擇一個年齡客群及一種風險偏好。';
  return;
 }
 if(output && !output.sourceRun){
  $('status').textContent='選項已變更。下方保留上次模擬，請先下載再切換結果。';
  return;
 }
 return $('sample').onclick();
};
await $('sample').onclick();
