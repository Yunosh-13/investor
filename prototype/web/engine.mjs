export const ages=['18–29','30–39','40–49','50–59','60+'], risks=['低','中','高'];
export const model='Qwen2.5-0.5B-Instruct Q4_K_M', revision='9217f5db79a29953eb74d5343926648285ec7e67';
export const modelURL='https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/'+revision+'/qwen2.5-0.5b-instruct-q4_k_m.gguf';
export const round=n=>Math.round((n+Number.EPSILON)*100)/100;
const fee=amount=>Math.max(1,Math.floor((amount+1e-9)*0.001425));
export function newAgent(age,risk){return {age,risk,cash:100000,shares:0,basis:0,realized:0,fills:0,rows:[]}}
export function execute(a,o,p){
 if(!o)return {status:'無有效指令'};
 if(o.action==='hold')return {status:'主動觀望'};
 let n,amount,commission,tax=0;
 if(o.action==='buy'){
  const cap=Math.min(a.cash,o.quantity);n=Math.floor(cap/p);
  while(n>0 && round(n*p)+fee(round(n*p))>cap)n--;
  if(!n)return {status:'未成交',why:'不足一股含費用'};
  amount=round(n*p);commission=fee(amount);a.cash=round(a.cash-amount-commission);
  a.basis+=amount+commission;a.shares+=n;
 }else{
  n=o.quantity==='all'?a.shares:o.quantity;
  if(!n||n>a.shares)return {status:'拒單',why:'無持股或超額賣出'};
  amount=round(n*p);commission=fee(amount);tax=Math.floor((amount+1e-9)*0.001);
  const basis=a.basis*n/a.shares;a.realized+=amount-commission-tax-basis;
  a.basis-=basis;a.shares-=n;a.cash=round(a.cash+amount-commission-tax);
 }
 a.fills++;return {status:'成交',price:p,shares:n,amount,fee:commission,tax};
}
export function validate(raw){
 const o=JSON.parse(raw);
 if(!o||!['buy','sell','hold'].includes(o.action)||typeof o.reason!=='string'||!o.reason.trim())throw Error('動作或理由格式錯誤');
 const q=o.quantity;
 if(o.action==='hold'?q!==0:o.action==='sell'&&q==='all'?false:!Number.isSafeInteger(q)||q<=0)throw Error('數量格式錯誤');
 return o;
}
export const system='你是模擬投資人。在今日收盤後，僅按提供的資訊決策。用 JSON 回答 action（buy、sell 或 hold）、quantity（買入的台幣預算正整數／賣出的整數股數或字串 all／觀望填 0）、reason（簡短中文理由）。現金不可透支，不能放空，下一交易日開盤才執行。';
export function prepare(a,h){
 const d=h.at(-1),prev=a.rows.at(-1);
 if(prev)prev.execution={day:d.day,...execute(a,prev.order,d.open)};
 const value=round(a.cash+a.shares*d.close);
 const row={day:d.day,cash:a.cash,shares:a.shares,realized:round(a.realized),unrealized:round(a.shares*d.close-a.basis),assets:value,weight:a.shares*d.close/value};
 const closes=h.slice(-120).map(d=>d.close), mean=n=>round(closes.slice(-n).reduce((x,y)=>x+y,0)/n);
 const input={客群:a.age,風險偏好:a.risk,目標:'資本增值',期間:'1至未滿5年',知識:'中等',經驗:'2年',標的:'0050',日期:d.day,近五日行情:h.slice(-5),近20日均價:mean(20),近120日均價:mean(120),近120日收盤區間:[Math.min(...closes),Math.max(...closes)],帳戶:{現金:a.cash,股數:a.shares,已實現損益:row.realized,帳面損益:row.unrealized,累計成交:a.fills},最近五次決策:a.rows.slice(-5).map(r=>({日期:r.day,指令:r.order,結果:r.execution}))};
 row.input=input;return row;
}
export const schemaGrammar=String.raw`root ::= "{\"action\":" decision ",\"reason\":\"" [^"\\\n\r]+ "\"}"
decision ::= "\"buy\",\"quantity\":" positive | "\"sell\",\"quantity\":" (positive | "\"all\"") | "\"hold\",\"quantity\":0"
positive ::= [1-9] [0-9]{0,6}
`;
export function closeRow(a,row,raw,last){row.raw=raw;try{row.order=validate(raw)}catch(e){row.error='輸出無效：'+e.message;row.order=null}
 row.execution={status:!row.order?'決策缺失':row.order.action==='hold'?'主動觀望':last?'期間結束未成交':'待下一交易日'};a.rows.push(row)}
