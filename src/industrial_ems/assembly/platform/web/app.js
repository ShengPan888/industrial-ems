"use strict";
// 所有数字都来自后端按当前时刻给出的数据，这里只负责显示和交互。
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const E=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const f=(x,n=1)=>x==null?"—":(Math.abs(x)<.5*10**-n?0:Number(x)).toFixed(n),hr=t=>`${+t}:00—${+t+1}:00`,sum=a=>a.reduce((x,y)=>x+y,0),mwh=x=>f(x/1000,2);
const PAGES=[["overview","园区总览"],["monitor","运行监视"],["forecast","源荷预测与分析"],["dispatch","优化调度"],["work","需求响应工作台"],["reports","报告中心"]];
const STEPS=[["邀约接收","9月23日 10:00"],["生产确认","9月23日 18:00"],["方案对比","生产限制前后"],["应邀审批","9月23日 19:00前"],["响应核算","9月25日 8:30"]];
// 同一种能源在所有页面用同一个颜色：购电蓝、光伏黄、储能绿、上网紫、负荷深灰蓝
const C={负荷:"#33475f",光伏:"#f5a623",购电:"#3b82f0",储能:"#19a67c",充电:"#9fdfc8",上网:"#9b7fd6",削减:"#e2563c",前:"#b9d4fb",后:"#3b82f0",实际:"#7a4fd0",日前:"#e2563c",日内:"#f08a24"};
const ICON={"monitor":"<path d=\"M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2\"/>","overview": "<rect width=\"7\" height=\"7\" x=\"3\" y=\"3\" rx=\"1\" /> <rect width=\"7\" height=\"7\" x=\"14\" y=\"3\" rx=\"1\" /> <rect width=\"7\" height=\"7\" x=\"14\" y=\"14\" rx=\"1\" /> <rect width=\"7\" height=\"7\" x=\"3\" y=\"14\" rx=\"1\" />", "forecast": "<path d=\"M3 3v16a2 2 0 0 0 2 2h16\" /> <path d=\"m19 9-5 5-4-4-3 3\" />", "dispatch": "<path d=\"M10 5H3\" /> <path d=\"M12 19H3\" /> <path d=\"M14 3v4\" /> <path d=\"M16 17v4\" /> <path d=\"M21 12h-9\" /> <path d=\"M21 19h-5\" /> <path d=\"M21 5h-7\" /> <path d=\"M8 10v4\" /> <path d=\"M8 12H3\" />", "work": "<path d=\"M15.914 4a1.5 1.5 0 0 0-2.474-1.561l-9 9A1.5 1.5 0 0 0 5.5 14h4.002a.5.5 0 0 1 .471.666L8.086 20a1.5 1.5 0 0 0 2.475 1.56l9-9A1.5 1.5 0 0 0 18.5 10h-3.997a.5.5 0 0 1-.472-.667z\" />", "reports": "<path d=\"M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z\" /> <path d=\"M14 2v5a1 1 0 0 0 1 1h5\" /> <path d=\"M10 9H8\" /> <path d=\"M16 13H8\" /> <path d=\"M16 17H8\" />", "ai": "<path d=\"M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z\" /> <path d=\"M20 2v4\" /> <path d=\"M22 4h-4\" /> <circle cx=\"4\" cy=\"20\" r=\"2\" />", "info": "<circle cx=\"12\" cy=\"12\" r=\"10\" /> <path d=\"M12 16v-4\" /> <path d=\"M12 8h.01\" />", "factory": "<path d=\"M12 16h.01\" /> <path d=\"M16 16h.01\" /> <path d=\"M3 19a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V8.5a.5.5 0 0 0-.769-.422l-4.462 2.844A.5.5 0 0 1 15 10.5v-2a.5.5 0 0 0-.769-.422L9.77 10.922A.5.5 0 0 1 9 10.5V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2z\" /> <path d=\"M8 16h.01\" />", "sun": "<circle cx=\"12\" cy=\"12\" r=\"4\" /> <path d=\"M12 2v2\" /> <path d=\"M12 20v2\" /> <path d=\"m4.93 4.93 1.41 1.41\" /> <path d=\"m17.66 17.66 1.41 1.41\" /> <path d=\"M2 12h2\" /> <path d=\"M20 12h2\" /> <path d=\"m6.34 17.66-1.41 1.41\" /> <path d=\"m19.07 4.93-1.41 1.41\" />", "battery": "<path d=\"m11 7-3 5h4l-3 5\" /> <path d=\"M14.856 6H16a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.935\" /> <path d=\"M22 14v-4\" /> <path d=\"M5.14 18H4a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h2.936\" />", "wallet": "<path d=\"M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1\" /> <path d=\"M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4\" />", "leaf": "<path d=\"M11 20a10 10 0 0 0 10-10 25.9 25.9 0 0 0-1.04-7.281 1 1 0 0 0-1.755-.325C15.833 5.5 13 5.5 9.8 6.1A7 7 0 0 0 11 20\" /> <path d=\"M2 21a5 5 0 0 1 2.911-4.544C7.613 15.212 8.351 15.24 11 13\" />", "clock": "<circle cx=\"12\" cy=\"12\" r=\"10\" /> <path d=\"M12 6v6l4 2\" />", "target": "<circle cx=\"12\" cy=\"12\" r=\"10\" /> <circle cx=\"12\" cy=\"12\" r=\"6\" /> <circle cx=\"12\" cy=\"12\" r=\"2\" />", "check": "<path d=\"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z\" /> <path d=\"m9 12 2 2 4-4\" />", "flow": "<rect width=\"8\" height=\"8\" x=\"3\" y=\"3\" rx=\"2\" /> <path d=\"M7 11v4a2 2 0 0 0 2 2h4\" /> <rect width=\"8\" height=\"8\" x=\"13\" y=\"13\" rx=\"2\" />", "key": "<path d=\"M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z\" /> <circle cx=\"16.5\" cy=\"7.5\" r=\".5\" fill=\"currentColor\" />", "bell": "<path d=\"M10.268 21a2 2 0 0 0 3.464 0\"/><path d=\"M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326\"/>"};
const icon=k=>`<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICON[k]}</svg>`;
const DAY="2026-09-24";
let page="overview",cur=null,bd=null,cases=[],samples=[],pick=0,view=0,tab="日前",kind="光伏",doc="decision",which="",charts=[],ready=false,playing=false,read=new Set,step=15,side="ai",talks={ai:[],doc:[]},intro={ai:null,doc:null};
const who={主管:"生产主管",负责:"能源管理负责人"};
const ended=c=>c&&c.状态.startsWith("结束"),limited=c=>c&&c.方案&&(Object.keys(c.方案.现场限制.最大削减).length>0||Object.keys(c.方案.现场限制.停用||{}).length>0);
/** 生产限制的文字：主管写的说明，加上不参与的设备。 */
const limTxt=c=>{const s=Object.entries((c.限制||{}).停用||{}).map(([t,v])=>hr(t)+v.join("、")+"不参与").join("；");return[c.现场说明,s].filter(Boolean).join("；")};
const planReady=c=>!!(c&&c.说明&&!["写现场说明","主管确认"].includes(c.等待));
/** 办到第几步（0—4），全部办完为5。 */
function stage(c){if(!c)return 0;if(ended(c))return c.决定&&c.决定.决定==="不参与"?4:c.结果?5:0;return{核对邀约:0,等待预测发布:1,写现场说明:1,主管确认:1,负责人决定:3,等待响应日:4,等待核算:4,确认核算:4}[c.等待]??0}
function reach(c,i){if(!c)return i===0;if(i===0)return true;if(i===1)return!!c.邀约;if(i<4)return planReady(c);return!!(c.决定&&c.决定.决定==="参与"&&(["等待响应日","等待核算","确认核算"].includes(c.等待)||ended(c)))}

/* ---------- 通用 ---------- */
async function api(u,b){const r=await fetch(u,b===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)});
 const j=await r.json().catch(()=>({错误:"服务没有正常返回"}));if(!r.ok)throw Error(j.错误||"请求有误");return j}
function err(e){$("#msg").textContent=e.message==="Failed to fetch"?"连不上平台，请确认黑色窗口没有关掉":e.message;$("#msg").style.display="block";clearTimeout(err.t);err.t=setTimeout(()=>$("#msg").style.display="none",6000)}
async function run(fn,t="正在处理……"){$("#busy").textContent=ready?t:"正在载入模型，约半分钟……";$("#busy").style.display="flex";$("#msg").style.display="none";try{await fn()}catch(e){err(e)}finally{$("#busy").style.display="none"}}
const on=(i,g)=>{const e=$(i);if(e)e.onclick=g},cid=()=>cur?cur.编号:"";
const card=(ti,body,o={})=>`<section class="card col ${o.c||""}"><h2>${o.i?icon(o.i):""}${ti}${o.r?`<span class="r">${o.r}</span>`:""}</h2>${body}</section>`;
const kv=rows=>`<dl class="kv">${rows.filter(Boolean).map(([a,b,c=""])=>`<div class="${c}"><dt>${a}</dt><dd>${b}</dd></div>`).join("")}</dl>`;
const strip=l=>`<section class="card strip${l.length===5?" s5":""}">${l.map(([i,n,v,u,x])=>`<div><span class="bad ${i}">${icon(i)}</span><div><small>${n}</small><b>${v}</b><em>${u}</em>${x?`<u>${x}</u>`:""}</div></div>`).join("")}</section>`;
function tabs(list,val,cb){$("#tabs").innerHTML=list.map(([k,n,ok=true,tip=""])=>`<button data-t="${k}" class="${k===val?"on":""}" ${ok?"":`disabled title="${tip}"`}>${n}</button>`).join("");$$("[data-t]").forEach(b=>b.onclick=()=>cb(b.dataset.t))}
/** 图下面的电价时段条。merge为真时把相邻的同类时段连起来。 */
function tou(merge,r=18){const t=bd.电价.类型,g=[];t.forEach((x,i)=>{const l=g[g.length-1];merge&&l&&l[0]===x?l[1]++:g.push([x,1,i])});
 return`<div class="tou" style="margin:0 ${r}px 0 56px">${g.map(([x,n,i])=>`<span class="t${{谷:0,平:1,峰:2}[x]??3}" style="flex:${n}" title="${i}:00—${i+n}:00 ${x}，${f(bd.电价.价[i],4)}元/kWh">${x[0]}</span>`).join("")}</div>`}

/* ---------- 启动、时钟、消息 ---------- */
const keep=()=>{try{sessionStorage.setItem("read",JSON.stringify([...read]))}catch(e){}};
async function boot(){try{read=new Set(JSON.parse(sessionStorage.getItem("read")||"[]"));prog=JSON.parse(sessionStorage.getItem("prog")||"{}")}catch(e){}
 $("#nav").innerHTML=PAGES.map(([k,n])=>`<button data-p="${k}">${icon(k)}<span>${n}</span></button>`).join("");$$("[data-p]").forEach(b=>b.onclick=()=>go(b.dataset.p));
 $("#bell").innerHTML=icon("bell")+'<i id="bn"></i>';$("#bell").onclick=()=>{const o=$("#ml").classList.toggle("open");$("#bell").setAttribute("aria-expanded",o);if(o)$("#toast").innerHTML=""};
 $("#kb").onclick=async()=>{$("#dk").showModal();try{const d=await api("/api/calls");$("#kl").innerHTML=d.次数?`<p>DeepSeek 已成功调用 ${d.次数} 次${d.失败?`，失败 ${d.失败} 次`:""}。最近几次：</p><table><tr><th>时间</th><th>用途</th><th>模型</th><th class="n">用时/秒</th></tr>${d.最近.map(x=>`<tr><td class="t">${E(x.时间)}</td><td>${E(x.用途)}</td><td>${E(x.模型)}</td><td class="n">${f(x.用时秒,1)}</td></tr>`).join("")}</table>`:'<p class="sub">还没有调用记录。</p>'}catch(e){err(e)}};$("#kc").onclick=()=>{$("#kv").value="";$("#dk").close()};
 $("#ks").onclick=async()=>{try{await api("/api/key",{密钥:$("#kv").value});$("#kv").value="";$("#dk").close();state()}catch(e){err(e)}};
 $("#rs").onclick=()=>{playing=false;$("#rl").innerHTML=samples.map((s,i)=>`<label><input type="radio" name="rp" value="${i}" ${i===pick?"checked":""}> ${E(s.名称)}</label>`).join("");$("#dr2").showModal()};$("#rc").onclick=()=>$("#dr2").close();
 $("#ro").onclick=()=>{pick=+(($("input[name=rp]:checked")||{}).value||0);$("#dr2").close();restart()};
 $("#ai").onclick=()=>drawer("ai");$("#pd").onclick=()=>drawer("doc");$("#ax").onclick=()=>drawer("");$("#as").onclick=()=>ask($("#aq").value);$("#aq").onkeydown=e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();ask($("#aq").value)}};
 $("#spd").onclick=()=>{step={15:30,30:60,60:15}[step];$("#spd").textContent="速度 ×"+step/15};
 addEventListener("keydown",e=>{if(e.key==="Escape"){if($("#dr").classList.contains("open"))drawer("");$("#ml").classList.remove("open")}});
 addEventListener("click",e=>{if(!e.target.closest("#ml,#bell"))$("#ml").classList.remove("open")});
 addEventListener("hashchange",()=>{const h=location.hash.slice(1);if(h!==page&&PAGES.some(p=>p[0]===h)){page=h;draw()}});addEventListener("resize",()=>charts.forEach(c=>c.resize()));
 const h=location.hash.slice(1);if(PAGES.some(p=>p[0]===h))page=h;$("#main").innerHTML='<section class="card">正在载入模型和数据，约半分钟……</section>';state();
 try{[cases,samples]=await Promise.all([api("/api/cases"),api("/api/samples")]);if(cases[0]&&!cases[0].状态.startsWith("结束"))cur=await api("/api/cases/"+cases[0].编号);view=Math.min(stage(cur),4);await refresh();if(bd.调度.执行){tab="日内";draw()}}catch(e){err(e)}}
async function state(){try{const s=await api("/api/state");ready=s.状态==="就绪";$("#st").innerHTML=`<i class="dot ${ready?"on":""}"></i>${s.状态==="失败"?"数据服务异常："+E(s.说明):ready?"数据服务正常":"数据服务启动中"}`;$("#kb").textContent=s.有密钥?"设置":"设置（未填密钥）";if(s.状态==="准备中")setTimeout(state,2500)}catch(e){err(e)}}
/** 重新取当前时刻的数据。六个页面、时钟和消息都用同一份，所以一起更新。 */
async function refresh(){const id=cid(),b=await api("/api/board?cid="+encodeURIComponent(id));if(id!==cid())return;bd=b;if(b.调度.执行&&!b.调度.执行.点数&&!prog[id]){setAt("日内",0);setAt("偏差",0)}draw();notify()}
function restart(){cur=null;view=0;tab="日前";which="";talks.ai=[];intro.ai=null;read=new Set;keep();page="overview";location.hash=page;run(async()=>{await api("/api/scenario",{情景:"正常"});await refresh();if($("#dr").classList.contains("open"))load(side)})}
const key=m=>cid()+m.键;
function notify(){const l=bd.消息,k=stage(cur);
 for(const m of l)if(cur&&m.去==="work"&&m.步<k&&m.键!=="结果")read.add(key(m));keep();const un=l.filter(m=>!read.has(key(m))),b=$("#bn");b.textContent=un.length||"";b.style.display=un.length?"":"none";
 $("#ml").innerHTML="<h3>消息通知</h3>"+l.map((m,i)=>`<button data-m="${i}" class="${read.has(key(m))?"":"un"}"><b>${E(m.标题)}</b><time>${E(m.时间)}</time><span>${E(m.内容)}</span></button>`).reverse().join("");$$("[data-m]").forEach(b=>b.onclick=()=>follow(l[+b.dataset.m]));
 const m=l[l.length-1],T=$("#toast");if(!m||read.has(key(m))){T.innerHTML="";T.dataset.msg="";return}if(T.dataset.msg===key(m))return;T.dataset.msg=key(m);
 T.innerHTML=`<div class="th">${icon("bell")}<b>${E(m.标题)}</b><time>${E(m.时间.slice(5))}</time></div><p>${E(m.内容)}</p><div class="row"><button class="b" id="tg">前往查看</button><button class="b g" id="tl">稍后处理</button></div>`;
 on("#tg",()=>follow(m));on("#tl",()=>{T.innerHTML=""});clearTimeout(notify.t);if(["结果","开始","解除","日终"].includes(m.键))notify.t=setTimeout(()=>{T.innerHTML=""},8000)}
async function follow(m){playing=false;for(const x of bd.消息)if(x.时间<=m.时间)read.add(key(x));keep();$("#toast").innerHTML="";$("#ml").classList.remove("open");
 if(!cur&&m.键==="邀约"){await run(async()=>{cur=await api("/api/cases",{原文:samples[pick].原文});read.add(cid()+"邀约");keep();cases=await api("/api/cases");view=0;page="work";location.hash=page;await refresh()},"正在接收邀约……");return}
 if(m.去==="work")view=reach(cur,m.步)?m.步:Math.min(stage(cur),4);if(m.键==="日终")tab="日内";page=m.去;location.hash=page;draw();notify()}
function go(p){page=p;location.hash=p;draw();notify()}
async function act(step,body,next,t){await run(async()=>{cur=await api(`/api/cases/${cur.编号}/${encodeURIComponent(step)}`,body);cases=await api("/api/cases");view=next(cur);await refresh()},t)}
const plus=(t,m)=>{const d=new Date(t.replace(" ","T")+":00");d.setMinutes(d.getMinutes()+m);const z=x=>String(x).padStart(2,"0");return`${d.getFullYear()}-${z(d.getMonth()+1)}-${z(d.getDate())} ${z(d.getHours())}:${z(d.getMinutes())}`};
/** 滚动优化、偏差分析各有自己的进度，从0开始，点各自的按钮才往前走。刷新页面后保留；没有记录的旧办理直接显示到现在。 */
let prog={},shot={};
const runTabs=["日内","偏差"],Q=()=>bd&&bd.调度.执行?bd.调度.执行.点数:0,at=k=>Math.min((prog[cid()]||{})[k]??Q(),Q()),setAt=(k,v)=>{(prog[cid()]??={})[k]=v;try{sessionStorage.setItem("prog",JSON.stringify(prog))}catch(e){}};
/** 取某个页签当前进度的结果。进度等于现在时直接用看板里的，否则按那个时刻另取。 */
async function shotAt(k){const id=cid(),q=at(k);if(q===Q())return bd.调度.执行;const s=shot[k];if(s&&s.id===id&&s.q===q)return s.d;const d=await api(`/api/exec?cid=${encodeURIComponent(id)}&q=${q}`);shot[k]={id,q,d};return d}
/** 运行一个页签：需要时推进平台时间；另一个页签已经运行过的时段，直接取已有结果。 */
async function play(k){if(playing){playing=false;return}playing=true;page="dispatch";tab=k;location.hash=page;
 try{while(playing&&at(k)<96){const q=Math.min(at(k)+step/15,96);if(q>Q()){const o=runTabs.find(x=>x!==k),keepO=at(o);cur=await api(`/api/cases/${cur.编号}/advance`,{到:plus(DAY+" 00:00",q*15)});setAt(o,keepO);bd=await api("/api/board?cid="+encodeURIComponent(cid()))}
  setAt(k,q);await shotAt(k);draw();notify();await new Promise(r=>setTimeout(r,170))}}catch(e){err(e)}
 playing=false;draw()}
/** 推进时间。9月24日全天连续播放，默认15分钟一格（和滚动优化的间隔相同），可以暂停、调速度。 */
async function advance(){if(playing){playing=false;return}const n=bd.下一步;if(!n)return;const one=async t=>{cur=await api(`/api/cases/${cur.编号}/advance`,{到:t})};
 if(n.播放&&(page==="work"||page==="dispatch"||page==="reports"&&doc!=="data"))return play("日内");
 if(!n.播放){await run(async()=>{await one(n.到);cases=await api("/api/cases");view=Math.min(stage(cur),4);if(view===3)view=2;which="";await refresh();if(n.到===DAY+" 00:00"){page="dispatch";tab="日内";location.hash=page;draw()}},n.到.endsWith("00:00")?"正在进行日内滚动优化……":"正在更新数据……");return}
 playing=true;which="今";
 try{while(playing&&bd.时刻<n.到){const t=plus(bd.时刻,step);await one(t<n.到?t:n.到);await refresh();await new Promise(r=>setTimeout(r,170))}}catch(e){err(e)}playing=false;if(bd.时刻>=n.到)which="";draw()}
const pc=x=>x==null?"—":f(x*100)+"%",adv=()=>bd&&bd.下一步?`<button class="b" data-adv>${bd.下一步.文}</button>`:"";
function draw(){if(!bd)return;charts.forEach(c=>c.dispose());charts=[];const todo=!cur||["核对邀约","写现场说明","主管确认","负责人决定","确认核算"].includes(cur.等待);
 $("#title").textContent=PAGES.find(p=>p[0]===page)[1];$("#tabs").innerHTML="";
 $$("[data-p]").forEach(b=>{const o=b.dataset.p===page;b.classList.toggle("on",o);o?b.setAttribute("aria-current","page"):b.removeAttribute("aria-current");b.classList.toggle("todo",b.dataset.p==="work"&&todo||b.dataset.p==="monitor"&&bd.监视.异常.length>0)});
 $("#ck").innerHTML=`<span>${E(bd.时刻.slice(0,10))} ${E(bd.星期)}</span><b>${E(bd.时刻.slice(11))}</b>`;
 const n=bd.下一步,A=$("#adv");A.style.display=n?"":"none";if(n){A.textContent=playing?"暂停":"▶ "+n.文;A.onclick=advance}let sp=n&&n.播放;
 if(page==="dispatch"&&bd.调度.执行){A.style.display="none";sp=false;const k=tab,o=k==="日内"?"偏差":"日内";      // 9月24日起，日前和动辅页签没有运行按钮
  if(runTabs.includes(k)){const nm={日内:"滚动优化",偏差:"偏差分析"};A.style.display="";
   if(at(k)<96){sp=true;A.textContent=playing?"暂停":(at(k)?"▶ 继续":"▶ 开始")+nm[k];A.onclick=()=>play(k)}
   else if(at(o)<96){A.textContent="去"+nm[o];A.onclick=()=>{tab=o;draw()}}
   else if(n){A.textContent="▶ "+n.文;A.onclick=advance}else A.style.display="none"}}
 $("#spd").style.display=sp?"":"none";
 ({overview,monitor,forecast,dispatch,work,reports})[page]($("#main"));$$("[data-adv]").forEach(b=>b.onclick=advance)}

/* ---------- 图 ---------- */
const H24=[...Array(24)].map((_,i)=>i+":00"),H96=[...Array(96)].map((_,i)=>`${i/4|0}:${String(i%4*15).padStart(2,"0")}`);
const L=(n,y,c,o={})=>({name:n,type:"line",data:y,showSymbol:false,itemStyle:{color:c},...o,lineStyle:{width:2,...(o.lineStyle||{})}}),B=(n,y,c,o={})=>({name:n,type:"bar",data:y,barMaxWidth:16,itemStyle:{color:c},...o});
const axY=(n,o={})=>({type:"value",name:n,nameTextStyle:{align:"left",color:"#7688a0"},axisLabel:{color:"#7688a0",formatter:v=>String(v)},splitLine:{lineStyle:{type:"dashed",color:"#e3e9f2"}},...o});
function opt(x,every,series,o={}){return{animation:false,textStyle:{fontFamily:"Microsoft YaHei, Noto Sans CJK SC, sans-serif"},tooltip:{trigger:"axis",confine:true,valueFormatter:v=>v==null?"—":f(v)+" kW"},axisPointer:{label:{formatter:p=>p.seriesData&&p.seriesData[0]&&x.length%24===0?span(p.seriesData[0].dataIndex,x.length/24):p.value}},legend:{top:0,right:8,itemWidth:14,itemHeight:9,itemGap:9,textStyle:{color:"#52647c"},data:series.filter(x=>x.name!=="_").map(x=>x.name)},grid:{left:56,right:18,top:40,bottom:26},
 xAxis:[cat(x),clock()],yAxis:axY("功率/kW"),series,...o}}
function mk(id,o){const e=$(id);if(!e)return;if(e.clientWidth<470)[].concat(o.xAxis).forEach(a=>{if(a.max===24)a.interval=e.clientWidth<300?6:4});const c=echarts.init(e);c.setOption(o);charts.push(c)}
/** 响应时段底色只画在9月24日的图上。横轴有两条：看不见的分格轴放数据，看得见的时间轴（0—24点）放刻度和响应时段底色，这样整点对得准。 */
const cat=(x,g=0)=>({type:"category",data:x,gridIndex:g,show:false}),clock=(g=0,label=true)=>({type:"value",min:0,max:24,interval:2,gridIndex:g,position:"bottom",splitLine:{show:false},axisLine:{show:false},axisTick:{show:label},axisLabel:{show:label,color:"#7688a0",formatter:v=>v+":00"},axisPointer:{show:false,triggerTooltip:false}});
function win(day){if(!cur||!cur.邀约||day!==DAY||cur.状态==="结束：不参与")return[];const y=cur.邀约;return[{name:"_",type:"line",xAxisIndex:1,data:[[0,null]],tooltip:{show:false},markArea:{silent:true,itemStyle:{color:"rgba(226,86,60,.10)"},label:{color:"#d4452c",position:"top",distance:3},data:[[{name:"响应时段",xAxis:y.开始},{xAxis:y.结束}]]}}]}
/** 第q个15分钟对应的时刻。winq：响应时段底色等运行到那里才出现。 */
const tq=q=>q>=96?"24:00":H96[q],winq=q=>cur&&cur.邀约&&q>=cur.邀约.开始*4?win(DAY):[];
/** 当前时刻的竖线，只在9月24日运行中画。 */
const now=q=>q>0&&q<96?[{name:"_",type:"line",xAxisIndex:1,data:[[0,null]],tooltip:{show:false},markLine:{silent:true,symbol:"none",lineStyle:{color:"#20344a",type:"solid",width:1.4},label:{formatter:"运行到 "+tq(q),color:"#20344a",position:"insideEndTop"},data:[{xAxis:q/4}]}}]:[];
/** 提示框标题写成时间段，例如 14:00—15:00。 */
const span=(i,n)=>{const t=k=>`${k/n|0}:${String(k%n*60/n).padStart(2,"0")}`;return t(i)+"—"+t(i+1)};

/* ---------- 1 园区总览 ---------- */
/** 能流图。高度按电量成比例，太小的流留出放文字的位置。 */
function sankey(g){const F=g.能流,W=460,H=270,L=[["电网购电","#bfd9fc","#2f74e0"],["光伏发电","#fde0a6","#dc8d06"],["储能放电","#b4e6d4","#14916b"]],R=[["园区用电","#ccd7e6","#43597a"],["储能充电","#b4e6d4","#14916b"],["余电上网","#ddd1f3","#7f62c2"]];
 const tot=sum(L.map(x=>F[x[0]])),k=172/tot,y0=49,bx=W/2-5,x1=100,x2=W-100;
 const place=l=>{const h=l.map(x=>F[x[0]]*k),s=h.map(v=>Math.max(v,44)),gap=8,all=sum(s)+gap*(l.length-1);let y=(H-all)/2;return l.map((x,i)=>{const o={n:x[0],c:x[1],d:x[2],v:F[x[0]],h:h[i],y:y+(s[i]-h[i])/2};y+=s[i]+gap;return o})};
 let o="";const side=(l,left)=>{let b=y0;for(const p of place(l)){const xa=left?x1:bx+10,xb=left?bx:x2,ya=left?p.y:b,yb=left?b:p.y,m=(xa+xb)/2;
  if(p.v>0.5)o+=`<path d="M${xa},${ya}C${m},${ya} ${m},${yb} ${xb},${yb}V${yb+p.h}C${m},${yb+p.h} ${m},${ya+p.h} ${xa},${ya+p.h}Z" fill="${p.c}"><title>${p.n} ${mwh(p.v)} MWh</title></path>`;
  const h=Math.max(p.h,1.5);o+=`<rect x="${left?x1-6:x2}" y="${p.y}" width="6" height="${h}" fill="${p.d}"/>`;const tx=left?x1-14:x2+14,ty=p.y+p.h/2,an=left?"end":"start";
  o+=`<text x="${tx}" y="${ty-4}" text-anchor="${an}" class="sn">${p.n}</text><text x="${tx}" y="${ty+14}" text-anchor="${an}" class="sv" fill="${p.d}">${mwh(p.v)}</text>`;b+=p.h}};side(L,true);side(R,false);
 return`<svg class="sankey" viewBox="0 0 ${W} ${H}" role="img" aria-label="${E(g.名称)}能源流向：${[...L,...R].map(x=>x[0]+mwh(F[x[0]])+"兆瓦时").join("，")}">${o}<rect x="${bx}" y="${y0}" width="10" height="172" rx="2" fill="#33475f"/></svg>`}
function overview(M){const n=bd.今日,g=bd.昨日,x=g.费用,P=bd.参数,F=g.能流,soc=n.储能电量/P.储能容量*100,hm=bd.时刻.slice(11),now=n.点数>0;
 const w=which||(n.日期===DAY&&now?"今":"昨"),q=w==="今"?n:g,tc=s=>["响应中","已完成"].includes(s)?"ok":["未参与","不参与"].includes(s)?"off":"todo";
 M.innerHTML=strip([["factory","今日用电量",mwh(n.用电量),"MWh",now?"当前负荷 "+f(n.当前负荷,0)+" kW":"刚开始运行"],["sun","今日光伏发电量",mwh(n.光伏发电量),"MWh",now?"当前出力 "+f(n.当前光伏,0)+" kW":"刚开始运行"],["battery","储能荷电状态",f(soc,0),"%",`电量 ${f(n.储能电量,0)} kWh`],["wallet",E(g.名称)+"运行费用",f(x.运行费用,0),"元","购电费 "+f(x.购电费,0)+" 元"],["leaf",E(g.名称)+"碳排放",f(g.碳排放/1000,2),"tCO₂","购电 "+mwh(F.电网购电)+" MWh"]])
 +`<div class="r1">${card("源荷功率曲线",`<div class="chart" id="g1"></div>${tou(true)}`,{r:`<span class="seg"><button data-w="昨" class="${w==="昨"?"on":""}">${E(g.名称)}</button><button data-w="今" class="${w==="今"?"on":""}">${E(n.名称)}（今日）</button></span>`})}${card("园区全景",`<div class="park"><img src="/static/park.png" alt="${PARK}空间示意图：电网进线、屋顶光伏、厂房和储能"></div><div class="lg"><span style="--c:#235c93">公共电网</span><span style="--c:#1d4f91">屋顶光伏</span><span style="--c:#8fb0c8">厂房</span><span style="--c:#e0a04f">储能</span></div>`)}</div>
 <div class="r2">${card("能量流向",sankey(g)+`<div class="ec"><span title="（用电量−购电量）÷用电量">绿电占比<b>${f(g.绿电占比)}%</b></span><span title="（光伏发电量−上网电量）÷光伏发电量">光伏消纳率<b>${f(g.光伏消纳率)}%</b></span></div>`,{r:`${E(g.名称)}全天，MWh`})}
 ${card("运行概况",kv([["今日上网电量",mwh(n.上网电量)+" MWh"],["当前购电功率",now?f(n.当前购电,0)+" kW":"—"],["用电较昨日同期",n.较昨日==null?"—":(n.较昨日>=0?"增加 ":"减少 ")+f(Math.abs(n.较昨日)*100)+"%"],["今日光伏消纳率",pc(bd.监视.平衡.光伏自用比例)],["今日绿电占比",pc(bd.监视.平衡.用电自给比例)],n.削减电量>0?["响应削减电量",f(n.削减电量)+" kWh"]:["光伏逆变器容量",f(P.逆变器容量/1000,2)+" MW"]]),{r:"截至"+hm})}
 ${card("需求响应",kv(bd.参与.map(p=>[E(p.日期),`<span class="tag ${tc(p.状态)}">${E(p.状态)}</span>`]))+`<button class="b" id="tow" style="margin-top:auto">${cur?"查看办理情况":"查看邀约"}</button>`)}</div>`;
 on("#tow",()=>cur?go("work"):follow(bd.消息[0]));$$("[data-w]").forEach(b=>b.onclick=()=>{which=b.dataset.w;draw()});
 const ar=a=>({areaStyle:{opacity:a}});mk("#g1",opt(H96,0,[L("园区负荷",q.曲线.负荷,C.负荷,ar(.05)),L("光伏出力",q.曲线.光伏,C.光伏,ar(.14)),L("电网购电",q.曲线.购电,C.购电,ar(.10)),...win(q.日期)],{yAxis:axY("功率/kW",{min:0,max:6000,interval:1000})}))}

/* ---------- 运行监视 ---------- */
const PART={生产一线:"#33475f",生产二线:"#6f86a3",生产三线:"#b3c1d3",空压站:"#3b82f0",制冷站:"#22b8c4",水泵:"#19a67c",照明及其他:"#f5a623"};
/** 通信拓扑：平台—网关—设备。断线的画红色虚线。 */
function topo(G){const n=sum(G.map(g=>g.设备.length)),H=26,top=6,W=700,all=n*H+(G.length-1)*10,mid=top+all/2,bad={中断:"#d03a34",越限:"#d9780b",状态不符:"#d9780b"};let y=top,o="";
 for(const g of G){const h=g.设备.length*H,c=y+h/2,k=g.在线?"#19a67c":"#d03a34";
  o+=`<path d="M92,${mid}C130,${mid} 120,${c} 158,${c}" fill="none" stroke="${k}" stroke-width="1.8" ${g.在线?"":'stroke-dasharray="5 4"'}/>`;
  g.设备.forEach((d,i)=>{const yy=y+i*H+H/2,q=bad[d.结论]||"#19a67c",off=d.结论==="中断";o+=`<path d="M262,${c}C296,${c} 286,${yy} 320,${yy}" fill="none" stroke="${off?"#d03a34":"#a9d9c6"}" stroke-width="1.4" ${off?'stroke-dasharray="5 4"':""}/><circle cx="326" cy="${yy}" r="4.5" fill="${q}"/><text x="338" y="${yy+4.5}" class="tn">${E(d.名称)}</text><text x="470" y="${yy+4.5}" class="ts" ${d.结论==="正常"?"":`style="fill:${q}"`}>${off?"通信中断":E(d.状态)}</text><text x="640" y="${yy+4.5}" text-anchor="end" class="tn" ${d.结论==="越限"?`style="fill:${q}"`:""}>${d.功率==null?"—":f(d.功率,0)}</text><text x="646" y="${yy+4.5}" class="ts">kW</text>`});
  o+=`<rect x="158" y="${c-15}" width="104" height="30" rx="7" fill="#fff" stroke="${k}" stroke-width="1.5"/><text x="210" y="${c+4.5}" text-anchor="middle" class="tn">${E(g.名称)}</text>`;y+=h+10}
 return`<svg class="topo" viewBox="0 0 ${W} ${all+top*2}" role="img" aria-label="通信拓扑，共${n}台设备">${o}<rect x="6" y="${mid-24}" width="86" height="48" rx="9" fill="#1f6be0"/><text x="49" y="${mid-2}" text-anchor="middle" style="fill:#fff;font-size:14px;font-weight:600">能量管理</text><text x="49" y="${mid+15}" text-anchor="middle" style="fill:#fff;font-size:14px;font-weight:600">平台</text></svg>`}
function monitor(M){const m=bd.监视,q=m.质量,b=m.平衡,n=m.点数,P0=k=>q?pc(q[k]):"—",tot=sum(Object.values(m.感知).filter(x=>x!=null))||1,none='<p class="sub">当天刚开始，还没有数据。</p>';
 M.innerHTML=strip([["check","设备在线率",P0("在线率"),"",q?`在线 ${q.在线} / ${q.设备数} 台`:""],["dispatch","数据完整率",P0("完整率"),"",q?`今日收到 ${q.收到} / ${q.应收} 个读数`:""],["target","遥测合格率",P0("合格率"),"","总表与分表之和相差不超过2%"],["monitor","遥信正确率",P0("遥信正确率"),"","运行状态与功率相符"]])
 +`<div class="grid c21" style="flex:none">${card("网络与设备状态",`${topo(m.网关)}`,{r:`<label>模拟情景 <select id="sc">${m.情景表.map(x=>`<option ${x===m.情景?"selected":""}>${E(x)}</option>`).join("")}</select></label>`})}
 ${card("负荷感知",n?`<table>${Object.entries(m.感知).map(([k,v])=>`<tr><td class="t"><i class="sw" style="background:${PART[k]}"></i>${E(k)}${k===m.推算?' <span class="tag todo">推算</span>':""}</td><td style="width:38%"><div class="meter"><i style="width:${v==null?0:v/tot*100}%;background:${PART[k]}"></i></div></td><td class="n">${v==null?'<span class="warn">不可用</span>':f(v,0)+" kW"}</td></tr>`).join("")}</table>${m.异常.length?`<div class="note" style="margin-bottom:0">${m.异常.map(x=>`${E(x.设备)}：${E(x.说明)}`).join("<br>")}${m.推算?`<br>${E(m.推算)}按总表减其余分表推算。`:""}${m.不可信设备.length?"<br>参与需求响应前需要现场核实。":""}</div>`:""}`:none,{c:"scroll",r:"现在各部分用电"})}</div>
 <div class="grid c2 fill">${card("分项负荷曲线",'<div class="chart" id="m1"></div>',{r:"今日，按分表读数，kW"})}${card("用能自平衡",'<div class="chart" id="m2"></div>',{r:`光伏消纳率 <b class="green">${pc(b.光伏自用比例)}</b>　绿电占比 <b class="green">${pc(b.用电自给比例)}</b>　${b.并网功率==null?"":b.并网功率>=0?"正在购电 "+f(b.并网功率,0)+" kW":"正在上网 "+f(-b.并网功率,0)+" kW"}`})}</div>`;
 on("#sc",null);$("#sc").onchange=e=>run(async()=>{bd=await api("/api/scenario",{cid:cid(),情景:e.target.value});draw()});
 const day=bd.时刻.slice(0,10),ar=k=>({stack:"p",areaStyle:{opacity:.85},lineStyle:{width:0},itemStyle:{color:PART[k]}});
 mk("#m1",opt(H96,0,[...Object.keys(PART).map(k=>L(k,m.分项曲线[k],PART[k],ar(k))),...win(day)],{yAxis:axY("",{min:0,max:4000,interval:1000})}));
 mk("#m2",opt(H96,0,[B("光伏自用",b.光伏自用,C.光伏,stk()),B("储能放电",b.储能放电,C.储能,stk()),B("电网购电",b.购电,C.购电,stk()),B("余电上网",b.上网.map(v=>-v),C.上网,stk()),L("园区用电",b.用电,C.负荷),...win(day)],{yAxis:axY("功率/kW",{min:-4000,max:4000,interval:2000})}))}

/* ---------- 2 源荷预测与分析 ---------- */
function forecast(M){tabs([["光伏","光伏预测"],["负荷","负荷预测"]],kind,v=>{kind=v;draw()});const p=bd.预测,a=p[kind],pv=kind==="光伏",st=p.状态,D=E(p.名称),y=cur&&cur.邀约&&p.日期===DAY?cur.邀约:null,seg=[];if(y)for(let t=y.开始;t<y.结束;t++)seg.push(t);
 const S=[L("日前预测",a.日前.flatMap(v=>[v,v,v,v]),C.日前,{lineStyle:{type:"dashed"},step:"middle"})];
 if(st!=="日前"){S.push(L("日内预测",a.首步,C.日内),L(pv?"实际出力":"实际负荷",a.实际,C.实际));if(a.滚动&&a.滚动.length)S.push(L("未来4小时预测",[...Array(p.点数).fill(null),...a.滚动],C.日内,{lineStyle:{type:"dotted",width:2.5}}))}
 const head=st==="完成"?[["sun","日前预测电量",mwh(a.日前电量),"MWh"],["forecast","日内预测电量",mwh(a.首步电量),"MWh"],["work",pv?"实际发电量":"实际用电量",mwh(a.实际电量),"MWh"],["target","实际最大功率",f(a.实际峰值,0),"kW"]]
  :st==="日前"?[["sun",pv?"预计发电量":"预计用电量",mwh(a.日前电量),"MWh"],["target","预计最大功率",f(a.日前峰值,0),"kW"],["clock","最大功率时段",hr(a.日前峰时),""],["check","预测发布时间","9月23日 18:00",""]]
  :[["sun","全天日前预测电量",mwh(a.日前电量),"MWh"],["forecast","截至目前日前预测",mwh(a.日前同期电量),"MWh"],["work","截至目前实际",mwh(a.实际电量),"MWh"],["clock","当前时刻",bd.时刻.slice(11),""]];
 const row=(n,x)=>`<tr><td>${n}</td><td class="n">${f(x.MAE)}</td><td class="n">${f(x.RMSE)}</td><td class="n">${f(x.R2,3)}</td></tr>`,off=v=>(v>=a.实际电量?"偏高 ":"偏低 ")+f(Math.abs(v/a.实际电量-1)*100)+"%";
 const side=st==="完成"?card("预测误差",`<table><tr><th></th><th class="n">MAE/kW</th><th class="n">RMSE/kW</th><th class="n">R²</th></tr>${row("日前预测",a.日前精度)}${row("日内预测",a.首步精度)}</table>${kv([["日前预测电量与实际相比",off(a.日前电量)],["日内预测电量与实际相比",off(a.首步电量)]])}<p class="sub">按9月24日当天统计。</p>`,{c:"scroll",r:D})
  :card(seg.length?"响应时段源荷情况":"主要时段预测",`<table><tr><th>时段</th><th class="n">光伏</th><th class="n">负荷</th><th class="n">差值</th></tr>${(seg.length?seg:[8,10,12,14,16]).map(t=>`<tr><td class="t">${hr(t)}</td><td class="n">${f(p.光伏.日前[t],0)}</td><td class="n">${f(p.负荷.日前[t],0)}</td><td class="n">${f(p.光伏.日前[t]-p.负荷.日前[t],0)}</td></tr>`).join("")}</table><p class="sub">差值为光伏减负荷，为正时有余电上网，为负时由电网或储能补充。</p>`,{c:"scroll",r:"日前预测，kW"});
 const low=st==="完成"?[["逐小时平均绝对误差","日内预测"],["不同提前时间的平均绝对误差","提前15分钟到4小时"]]:st==="日内"?[["日内预测偏差","实际减日内预测"],["未来4小时预测",bd.时刻.slice(11)+"发布"]]:[["光伏与负荷差值","日前预测"],["光伏和负荷日前预测",D]];
 M.innerHTML=strip(head)+`<div class="grid c21 fill" style="flex:1.35">${card(D+(pv?"光伏出力":"园区负荷"),'<div class="chart" id="f1"></div>',{r:{日前:"日前预测",日内:"日前预测、日内滚动预测与实际",完成:"日前预测、日内预测与实际"}[st]})}${side}</div><div class="grid c2 fill">${card(low[0][0],'<div class="chart" id="f2"></div>',{r:low[0][1]})}${card(low[1][0],'<div class="chart" id="f3"></div>',{r:low[1][1]})}</div>`;
 mk("#f1",opt(H96,0,[...S,...win(p.日期)]));const er={legend:{show:false},yAxis:axY("误差/kW")},cx=(l,iv)=>({type:"category",data:l,axisLabel:{color:"#7688a0",interval:iv},axisTick:{show:false}});
 if(st==="完成"){mk("#f2",opt(H24,0,[B("平均绝对误差",a.逐时误差,C.购电)],er));mk("#f3",opt(a.逐步误差,0,[B("平均绝对误差",a.逐步误差,C.储能,{barMaxWidth:26})],{...er,xAxis:cx(a.逐步误差.map((_,i)=>(i+1)*15+"分"),1)}))}
 else if(st==="日内"){mk("#f2",opt(H96,0,[B("偏差",a.实际.map((v,i)=>v-a.首步[i]),C.购电,{barMaxWidth:8})],{legend:{show:false},yAxis:axY("偏差/kW")}));const r=a.滚动||[];if(r.length)mk("#f3",opt(r,0,[L("未来4小时预测",r,C.日内,{showSymbol:true,symbolSize:5})],{legend:{show:false},xAxis:cx(r.map((_,i)=>H96[p.点数+i]),3)}))}
 else{mk("#f2",opt(H24,0,[B("光伏减负荷",p.光伏.日前.map((v,i)=>v-p.负荷.日前[i]),C.光伏),...win(p.日期)],{legend:{show:false},yAxis:axY("差值/kW")}));mk("#f3",opt(H24,0,[L("负荷",p.负荷.日前,C.负荷,{step:"middle"}),L("光伏",p.光伏.日前,C.光伏,{step:"middle"}),...win(p.日期)]))}}

/* ---------- 3 优化调度 ---------- */
/** 三个页签：日前计划、日内滚动、运行偏差。9月24日运行中，后两个随时间逐格增长，还没到的时段没有实际值。 */
function dispatch(M){const d=bd.调度;let x=d.执行;if(!x&&tab!=="动辅"||tab==="动辅"&&!(d.参与&&cur&&cur.方案))tab="日前";const tip="9月24日0:00开始运行后可以查看";
 tabs([["日前","日前优化调度"],["日内","日内滚动优化",!!x,tip],["偏差","运行偏差分析",!!x,tip],["动辅","动辅设备调度",!!(d.参与&&cur&&cur.方案),"日前响应方案编制后可以查看"]],tab,v=>{playing=false;tab=v;draw()});if(runTabs.includes(tab)&&at(tab)!==Q()){const k=tab,s=shot[k];if(s&&s.id===cid()&&s.q===at(k))x=s.d;else{M.innerHTML='<section class="card">正在取数……</section>';shotAt(k).then(()=>{if(page==="dispatch"&&tab===k)draw()}).catch(err);return}}
 ({日前:planTab,日内:rollTab,偏差:deviation,动辅:auxTab})[tab](M,d,x)}
const socAxes=()=>({grid:{left:56,right:46,top:40,bottom:26},yAxis:[axY("功率/kW",{min:-600,max:600,interval:300}),axY("",{min:0,max:100,interval:25,splitLine:{show:false},axisLabel:{color:"#7688a0",formatter:"{value}%"}})]});
const pct=a=>a.map(v=>v/bd.参数.储能容量*100),SOC={yAxisIndex:1,tooltip:{valueFormatter:v=>v==null?"—":f(v)+"%"}},stk=o=>({stack:"s",barMaxWidth:22,...o}),chg={stack:"b",barMaxWidth:18};
function planTab(M,d,x){const z=d.计划,c=cur,r=d.参与&&c.方案,y=c&&c.邀约,D=E(d.名称),cutv=z.削减?z.削减.map((v,i)=>v-z.补用电[i]):d.负荷.map(()=>0),tag=`<span class="tag ${d.签==="已批准"?"ok":d.签==="待审批"?"todo":""}">${E(d.签)}</span>`,wrap=d.日期===DAY&&c&&planReady(c)&&c.初步方案.可以参与;
 const info=card("调度信息",kv([["调度日期",D],["优化范围","全天24小时，逐小时"],["求解状态",`<span class="tag ok">${E(d.求解状态||"—")}</span>`],["预计碳排放",f(d.预计碳排放/1000,2)+" tCO₂"],y&&d.日期===DAY&&["邀约时段",`${y.开始}:00—${y.结束}:00`],["计划状态",tag]]),{c:"scroll"});
 M.innerHTML=strip([["wallet","预计运行费用",f(d.预计费用),"元"],r?["target","预计响应收益",f(r.日前.预计响应收益),"元"]:["factory","预计用电量",mwh(sum(d.负荷)),"MWh"],r?["work","申报响应电量",f(r.日前.削减电量,2),"kWh"]:["sun","预计光伏发电量",mwh(sum(d.光伏)),"MWh"],["clock","优化求解共耗时",d.耗时==null?"—":f(d.耗时,3),"秒",r?"不参与、参与各解一次":"日前计划解一次"]])
 +`<div class="grid c21 fill"><div class="col" style="gap:14px;min-height:0">${card(D+"日前供电计划",`<div class="chart" id="d1"></div>${tou(false)}`,{c:"fill",r:tag})}${card("储能充放电与荷电状态",'<div class="chart" id="d2"></div>',{c:"fill"})}</div>
 <div class="col" style="gap:14px;min-height:0">${wrap?card(limited(c)?"生产限制前后的方案":"需求响应方案",cmpTable(c),{c:"scroll"}):card("全天电量计划",kv([["购电量",mwh(sum(z.购电))+" MWh"],["上网电量",mwh(sum(z.上网))+" MWh"],["储能充电量",f(sum(z.充电))+" kWh"],["储能放电量",f(sum(z.放电))+" kWh"]]))}${info}</div></div>`;
 const W=win(d.日期);
 const S=[B("电网购电",z.购电,C.购电,stk()),B("光伏供电",d.光伏.map((v,i)=>Math.max(0,v-z.上网[i])),C.光伏,stk()),B("储能放电",z.放电,C.储能,stk()),L("园区负荷",d.负荷.map((v,i)=>v-cutv[i]),C.负荷,{showSymbol:true,symbolSize:5})];
 mk("#d1",opt(H24,0,[...S,...W],{yAxis:axY("功率/kW",{min:0,max:5000,interval:1000})}));
 mk("#d2",opt(H24,0,[B("充电（负）",z.充电.map(v=>-v),C.充电,chg),B("放电（正）",z.放电,C.储能,chg),L("荷电状态",pct(z.储能电量.slice(1)),C.负荷,SOC),...W],socAxes()))}
function rollTab(M,d,x){const q=x.点数,w=x.滚动,z=x.曲线,R=x.响应&&x.响应.实际,T=tq,full=x.完成;
 const pv=z.光伏.map((v,i)=>Math.max(0,v-z.上网[i])),cmd=w?w.充电[0]-w.放电[0]:0;
 M.innerHTML=strip([["wallet",full?"全天运行费用":"累计运行费用",f(x.实际.运行费用),"元"],R?["target",full?"响应收益":"累计响应收益",f(R.响应收益),"元"]:["battery","累计充电量",f(x.实际.充电量),"kWh"],["clock","滚动优化次数",q+" / 96","次"],["leaf",full?"全天碳排放":"累计碳排放",f(x.实际.碳排放/1000,2),"tCO₂"]])
 +`<div class="grid c21 fill"><div class="col" style="gap:14px;min-height:0">${card("9月24日供电构成",`<div class="chart" id="d1"></div>${tou(false)}`,{c:"fill",r:q?"已执行 0:00—"+T(q):"还没有开始"})}${card("储能充放电与荷电状态",'<div class="chart" id="d2"></div>',{c:"fill"})}</div>
 <div class="col" style="gap:14px;min-height:0">${!q?card("本次滚动优化",'<p class="sub">点右上角“开始滚动优化”。从0:00起每15分钟优化一次，每次向前看4小时，只执行第一步。</p>'):w?card("本次滚动优化",kv([["优化时刻",T(q)],["优化范围",`${T(q)}—${T(q+w.点数)}`],["本次储能指令",Math.abs(cmd)<1?"待机":(cmd>0?"充电 ":"放电 ")+f(Math.abs(cmd),0)+" kW","hi"],["范围末储能电量",f(w.储能电量[w.点数-1],0)+" kWh"],["求解状态",`<span class="tag ok">${E(w.求解状态)}</span>`]]),{r:"每15分钟一次"}):""}
 ${card(full?"全天运行结果":"累计运行结果",kv([["购电量",mwh(x.实际.购电量)+" MWh"],["上网电量",mwh(x.实际.上网电量)+" MWh"],["储能充电量",f(x.实际.充电量)+" kWh"],["储能放电量",f(x.实际.放电量)+" kWh"],["响应削减电量",f(sum(z.削减)/4,2)+" kWh"],["购电费",f(x.实际.购电费)+" 元"],["上网收入",f(x.实际.上网收入)+" 元"],["储能损耗费",f(x.实际.储能损耗费)+" 元"]]),{c:"scroll",r:full?"9月24日":"0:00—"+T(q)})}</div></div>`;
 const W=[...winq(q),...now(q)];
 mk("#d1",opt(H96,0,[B("电网购电",z.购电,C.购电,stk()),B("光伏供电",pv,C.光伏,stk()),B("储能放电",z.放电,C.储能,stk()),L("园区负荷",z.负荷,C.负荷),...W],{yAxis:axY("功率/kW",{min:0,max:5000,interval:1000})}));
 mk("#d2",opt(H96,0,[B("充电（负）",z.充电.map(v=>-v),C.充电,chg),B("放电（正）",z.放电,C.储能,chg),L("荷电状态",pct(z.储能电量.slice(1)),C.负荷,SOC),...W],socAxes()))}
/** 动辅设备：响应时段少用多少，前后补多少。 */
function auxTab(M,d){const r=cur.方案,p=r.日前,Q=r.能力.设备,K=p.设备,win1=[...win(DAY)],s1=[],before=H24.map((_,i)=>sum(Q.map(x=>x.基线[i]))),after=before.map((v,i)=>v+sum(K.map(x=>x.补用电[i]-x.削减[i])));
 M.innerHTML=strip([["target","响应削减电量",f(p.削减电量,2),"kWh"],["battery","响应前后补用电",f(p.补用电量,2),"kWh"],["wallet","预计费用节约",f(p.预计费用节约),"元","已计入补用电的费用"],["work","预计响应收益",f(p.预计响应收益),"元"]])
 +`<div class="grid c21 fill"><div class="col" style="gap:14px;min-height:0">${card("各设备调节功率",'<div class="chart" id="x1"></div>',{c:"fill",r:"负值为少用电，正值为补用电"})}${card("动辅设备合计用电",'<div class="chart" id="x2"></div>',{c:"fill",r:"按基线负荷计算，不含生产线"})}</div>
 ${card("各设备的安排",`<table><tr><th>设备</th><th class="n">削减/kWh</th><th class="n">补用电/kWh</th></tr>${Q.map((x,i)=>`<tr><td><i class="sw" style="background:${PART[x.名称]}"></i>${E(x.名称)}<br><span class="sub">${E(x.做法)}</span></td><td class="n">${f(sum(K[i].削减),2)}</td><td class="n">${f(sum(K[i].补用电),2)}</td></tr>`).join("")}</table><p class="sub">生产线不参与。设备能力和补用电系数是场景设定值。</p>`,{c:"scroll",r:"9月24日"})}</div>`;
 K.forEach(x=>s1.push(B(x.名称,x.补用电.map((v,i)=>+(v-x.削减[i]).toFixed(3)),PART[x.名称],stk())));
 mk("#x1",opt(H24,2,[...s1,...win1]));mk("#x2",opt(H24,2,[L("响应前",before,C.负荷,{step:"middle",lineStyle:{type:"dashed"}}),L("响应后",after,C.购电,{step:"middle"}),...win1]))}
function deviation(M,d,x){const q=x.点数,up=a=>a.flatMap(v=>[v,v,v,v]),G=up(d.计划.购电.map((v,i)=>v-d.计划.上网[i])),R=x.曲线.购电.map((v,i)=>v-x.曲线.上网[i]),ul=up(d.负荷),us=up(d.光伏),el=x.原负荷.map((v,i)=>v-ul[i]),ep=x.曲线.光伏.map((v,i)=>v-us[i]),res=x.响应,a=x.同期计划,b=x.实际,full=x.完成;
 const rows=[["运行费用/元",a.运行费用,b.运行费用],...(res?[["响应补偿/元","响应补偿"],["费用节约/元","费用节约"],["响应收益/元","响应收益",1],["少购电量/kWh","少购电量"],["减排/kg CO₂","减排"]].map(([n,k,h])=>[n,res.计划[k],res.实际[k],h]):[]),["碳排放/kg CO₂",a.碳排放,b.碳排放]],span0=full?"全天":"0:00—"+tq(q);
 M.innerHTML=strip([["dispatch","PCC偏差电量",f(x.偏差电量),"kWh"],["sun","光伏偏差电量",f(x.光伏偏差电量),"kWh"],["factory","负荷偏差电量",f(x.负荷偏差电量),"kWh"],["wallet","运行费用偏差",f(b.运行费用-a.运行费用),"元"]])
 +`<div class="grid c21 fill"><div class="col" style="gap:14px;min-height:0">${card("PCC净功率：计划与实际",'<div class="chart" id="e1"></div>',{c:"fill",r:"正值购电，负值上网"})}${card("光伏和负荷偏差",'<div class="chart" id="e2"></div>',{c:"fill",r:"实际减日前预测"})}</div>
 <div class="col" style="gap:14px;min-height:0">${card("计划与实际对比",`<table><tr><th>项目</th><th class="n">日前计划</th><th class="n">实际</th></tr>${rows.map(([n,p,k,h])=>`<tr class="${h?"hi":""}"><td>${n}</td><td class="n">${f(p)}</td><td class="n">${f(k)}</td></tr>`).join("")}</table>`,{r:span0})}
 ${res?card("与不参与相比",'<div class="chart" id="e3"></div>',{c:"fill",r:"购电、上网变化"}):""}</div></div>`;
 const W=[...winq(q),...now(q)];
 mk("#e1",opt(H96,0,[L("日前计划",G.slice(0,q),C.日前,{step:"middle",lineStyle:{type:"dashed"}}),L("实际运行",R,C.日内),...W],{yAxis:axY("功率/kW",{min:-3000,max:5000,interval:2000})}));
 mk("#e2",opt(H96,0,[B("光伏偏差",ep,C.光伏,{barMaxWidth:8}),L("负荷偏差",el,C.负荷),...W],{yAxis:axY("偏差/kW",{min:-1500,max:1500,interval:500})}));
 if(res){const D=k=>x.曲线[k].map((v,i)=>+(v-res.曲线_不参与[k][i]).toFixed(3));mk("#e3",opt(H96,0,[B("购电变化",D("购电"),C.购电),B("上网变化",D("上网"),C.上网),...W],{yAxis:axY("变化/kW",{min:-300,max:300,interval:100})}))}}

/* ---------- 4 需求响应工作台 ---------- */
const need=["响应日","开始","结束","功率下限","功率上限","补偿单价"],U={功率下限:"kW",功率上限:"kW",补偿单价:"元/kWh"},NAME={发布方:"发布单位",编号:"邀约编号",申报截止:"反馈截止"};
function hl(t,qs){const v=[...new Set(qs.filter(Boolean))].sort((a,b)=>b.length-a.length),m=[];for(const q of v){const i=t.indexOf(q);if(i>=0&&!m.some(x=>i<x[1]&&i+q.length>x[0]))m.push([i,i+q.length])}
 m.sort((a,b)=>a[0]-b[0]);let o="",p=0;for(const[a,b]of m){o+=E(t.slice(p,a))+"<mark>"+E(t.slice(a,b))+"</mark>";p=b}return o+E(t.slice(p))}
const person=k=>`<label for="p">处理人</label><input class="s" id="p" style="width:150px" value="${E(who[k])}">`,P=()=>$("#p").value;
function work(M){const c=cur,k=stage(c);if(!c){M.innerHTML=card("需求响应邀约",`<p>收到1条待处理的邀约通知。</p><div><button class="b" id="tog">查看邀约</button></div>`,{i:"bell"});on("#tog",()=>follow(bd.消息[0]));return}
 M.innerHTML=`<section class="card steps">${STEPS.map(([s,t],i)=>`<button data-v="${i}" class="${i===view?"on ":""}${i<k&&reach(c,i)?"done":i===k&&!ended(c)?"now":""}" ${reach(c,i)?"":"disabled"}><i>${i<k&&reach(c,i)?"✓":i+1}</i><span><b>${s}</b><small>${t}</small></span></button>`).join("")}</section><div class="fill col" id="w" style="min-height:0;gap:14px"></div>`;
 $$("[data-v]").forEach(b=>b.onclick=()=>{view=+b.dataset.v;draw()});const W=$("#w");
 if(c.中断){W.innerHTML=card("处理中断",'<p>上次处理没有完成，可以继续。</p><div><button class="b" id="cont">继续处理</button></div>');on("#cont",()=>run(async()=>{cur=await api(`/api/cases/${cur.编号}/continue`,{});view=Math.min(stage(cur),4);await refresh()}));return}
 [w1,w2,w3,w4,w5][view](W,c);$$("[data-n]").forEach(b=>b.onclick=()=>{view=+b.dataset.n;draw()})}
function w1(W,c){const j=c.解析,ask=c.等待==="核对邀约",ord=["发布方","编号","响应日","开始","结束","功率下限","功率上限","补偿单价","申报截止"];
 const rows=ord.map(k=>[k,j.字段[k]]).filter(([,x])=>x.状态!=="未写明").map(([k,x])=>{const bad=need.includes(k)&&!["已核对","人工填写"].includes(x.状态);
  const v=ask&&bad?`<input class="s" data-k="${k}" value="${E(x.值??"")}" aria-label="${E(x.名称)}" placeholder="${{响应日:"2026-09-24",开始:"14:00",结束:"16:00"}[k]||"请填写"}"> ${U[k]||""}`:`${E(x.值??"—")} ${x.值!=null&&U[k]||""}`;
  return`<tr><td class="t">${NAME[k]||E(x.名称)}</td><td>${v}</td><td class="${bad?"warn":"sub"}">${bad?(x.状态==="缺少"?(j.大模型成功===false?"未读取到，请按原文填写":"原文未写明，请补充"):E(x.问题)):x.状态==="人工填写"?"人工补充":E(x.原文.length>26?x.原文.slice(0,26)+"…":x.原文)}</td></tr>`}).join("");
 W.innerHTML=`<div class="grid c2 fill">${card("邀约原文",`<div class="raw fill">${hl(c.原文,Object.values(j.字段).map(x=>x.原文))}</div>`)}${card("邀约要点",`<div class="scroll"><table><tr><th>项目</th><th>内容</th><th>原文对应</th></tr>${rows}</table></div>${j.矛盾.length?`<div class="note">原文前后不一致：${j.矛盾.map(E).join("；")}</div>`:""}${ask&&j.需要人工?`<p class="warn">${E(j.提示)}</p>`:""}
 <div class="row" style="margin-top:auto">${ask?person("负责")+`<button class="b" id="ok1">确认，登记邀约</button>${j.需要人工?'<button class="b g" id="re1">重新读取</button>':""}`:c.等待==="等待预测发布"?`<span class="sub">邀约已登记。18:00发布次日预测和基线负荷后，由生产主管确认。</span>${adv()}`:'<button class="b" data-n="1">下一步：生产确认</button>'}</div>`,{c:"scroll"})}</div>`;
 on("#ok1",()=>{const o={};need.forEach(k=>o[k]=j.字段[k].值??"");$$("[data-k]").forEach(e=>o[e.dataset.k]=e.value.trim());who.负责=P();act("核对邀约",{人:P(),字段:o},()=>0,"正在登记……")});on("#re1",()=>act("核对邀约",{人:P(),重读:true},()=>0,"正在重新读取……"))}
function w2(W,c){const r=c.初步方案;if(!r){W.innerHTML=card("生产确认",`<p>基线负荷要用到9月23日响应时段的负荷，次日光伏、负荷预测在18:00发布。发布后由生产主管确认响应时段的生产安排。</p><div>${adv()}</div>`);return}
 const cap=card("基线负荷与可削减功率",`<table><tr><th>时段</th><th class="n">基线负荷/kW</th><th class="n">可中断能力/kW</th><th class="n">可削减功率/kW</th></tr>${r.能力.逐时.map(x=>`<tr><td class="t">${hr(x.小时)}</td><td class="n">${f(x.基线负荷,2)}</td><td class="n">${f(x.可中断能力,2)}</td><td class="n">${x.参与?f(x.可削减功率,2):"低于邀约下限"}</td></tr>`).join("")}</table><p class="sub">基线负荷取${r.能力.参考日.map(d=>`${+String(d).slice(5,7)}月${+String(d).slice(8,10)}日`).join("、")}同时段平均值。</p><h2 style="margin-top:6px">动辅设备可削减功率</h2><table><tr><th>设备</th>${r.能力.逐时.map(x=>`<th class="n">${hr(x.小时)}</th>`).join("")}<th>做法</th></tr>${r.能力.设备.map(x=>`<tr><td class="t">${E(x.名称)}</td>${r.能力.逐时.map(h=>`<td class="n">${f(x.上限[h.小时],2)}</td>`).join("")}<td class="sub">${E(x.做法)}</td></tr>`).join("")}</table><p class="sub">单位kW。可中断能力为各设备之和，生产线不参与。</p>`,{c:"scroll",r:"9月24日"});
 const w=c.等待==="写现场说明",q=c.等待==="主管确认",d=c.读懂,bad=bd.监视.不可信设备;let t,h;
 if(!r.可以参与){t="生产确认";h=`<p>各时段可削减功率都低于邀约下限${f(c.邀约.功率下限,0)} kW，不需要安排生产确认。</p><div><button class="b" data-n="3">下一步：应邀审批</button></div>`}
 else if(w){t="生产安排确认";h=`${c.决定&&c.决定.决定==="退回"?`<div class="note">审批已退回${c.决定.意见?"："+E(c.决定.意见):""}</div>`:""}<p>请确认9月24日${c.邀约.开始}:00—${c.邀约.结束}:00的生产安排。响应期间需要减少用电，如有不能停或只能少减的情况，请写明。</p><label class="sub" for="t">生产限制说明</label><textarea id="t" style="min-height:110px" placeholder="例如：15:00以后不能停机">${E(c.现场说明||"")}</textarea><div class="row">${person("主管")}<button class="b" id="ok2">提交说明</button><button class="b g" id="no2">无生产限制</button></div>`}
 else{t="生产确认单";const L0=c.限制.最大削减;h=`${kv([["生产限制说明",E((q?c.现场说明:limTxt(c))||"无生产限制")]])}${q&&d.需要追问.length?`<div class="note">请补充：<br>${d.需要追问.map(E).join("<br>")}</div>`:q&&!d.大模型成功?`<div class="note">${E(d.提示)}</div>`:""}
  <table><tr><th>时段</th><th class="n">可削减功率/kW</th><th>生产允许上限/kW</th></tr>${r.能力.逐时.map(x=>{const v=d.最大削减[x.小时],z=L0[x.小时],m=d.逐条.find(a=>a.影响.includes(x.小时)&&a.备注);return`<tr><td class="t">${hr(x.小时)}</td><td class="n">${f(x.可削减功率,2)}</td><td>${q?`<input class="s" data-h="${x.小时}" aria-label="${hr(x.小时)}生产允许上限" value="${v==null?"":+(+v).toFixed(2)}" placeholder="${d.需要人工填?"请填写":"不限制"}"> <button class="lk" data-z="${x.小时}">不响应</button>${m?`<br><span class="sub">${E(m.备注)}</span>`:""}`:z==null?"不限制":z===0?"不参与响应":E(z)}</td></tr>`}).join("")}</table>
  ${q?`<p class="sub">填0表示该时段不参与响应${d.需要人工填?"，每个时段都要填写":"，留空表示不限制"}。</p><table><tr><th>参与的设备</th>${r.能力.逐时.map(x=>`<th>${hr(x.小时)}</th>`).join("")}</tr>${r.能力.设备.map(x=>`<tr><td class="t">${E(x.名称)}${bad.includes(x.名称)?' <span class="tag todo">数据异常</span>':""}</td>${r.能力.逐时.map(h=>`<td><input type="checkbox" checked data-dev="${E(x.名称)}" data-t0="${h.小时}" aria-label="${E(x.名称)}${hr(h.小时)}参与"></td>`).join("")}</tr>`).join("")}</table>${bad.length?`<div class="note">${bad.map(E).join("、")}的监测数据异常，请取消勾选，或现场核实。<br><label><input type="checkbox" id="chk"> 已现场核实，可以参与</label></div>`:""}<div class="row">${person("主管")}<button class="b" id="ok3">确认，编制方案</button><button class="b g" id="re3">修改说明</button></div>`:`<div class="row" style="margin-top:auto"><button class="b" data-n="2">下一步：方案对比</button></div>`}`}
 W.innerHTML=`<div class="grid c2 fill">${cap}${card(t,h,{c:"scroll",r:"生产主管"})}</div>`;
 on("#ok2",()=>{if(!$("#t").value.trim())return err(Error("请写明生产限制，或点“无生产限制”"));who.主管=P();act("写现场说明",{人:P(),说明:$("#t").value},()=>1,"正在整理确认单……")});on("#no2",()=>{who.主管=P();act("写现场说明",{人:P(),说明:""},()=>1)});$$("[data-z]").forEach(b=>b.onclick=()=>{$(`[data-h="${b.dataset.z}"]`).value="0"});
 on("#ok3",()=>{const o={};let miss=false;$$("[data-h]").forEach(e=>{const v=e.value.trim();if(!v&&d.需要人工填)miss=true;o[e.dataset.h]=v===""?null:v});if(miss)return err(Error("请把每个时段都填上"));who.主管=P();const stop={};$$("[data-dev]").forEach(e=>{if(!e.checked)(stop[e.dataset.t0]??=[]).push(e.dataset.dev)});act("主管确认",{人:P(),最大削减:o,停用:stop,已核实:!!($("#chk")||{}).checked},()=>2,"正在编制日前方案……")});on("#re3",()=>act("主管确认",{人:P(),重写:true},()=>1))}
function cmpTable(c){const a=c.初步方案,b=c.方案,l=limited(c),g=(r,k)=>r.可以参与?f(r.日前[k]):"—";
 const caps=a.能力.逐时.map((x,i)=>`<tr><td class="t">${hr(x.小时)}响应功率/kW</td>${l?`<td class="n">${f(x.可削减功率,2)}</td>`:""}<td class="n">${f(b.能力.逐时[i].可削减功率,2)}</td></tr>`).join("");
 const R=[["响应补偿/元","预计响应补偿"],["费用节约/元","预计费用节约"],["预计响应收益/元","预计响应收益"],["响应前后补用电/kWh","补用电量"],["少购电量/kWh","预计少购电量"],["减排/kg CO₂","预计减排"]];
 return`<table><tr><th>项目</th>${l?'<th class="n">限制前</th><th class="n">限制后</th>':'<th class="n">方案</th>'}</tr>${caps}${R.map(([n,k])=>`<tr class="${k==="预计响应收益"?"hi":""}"><td>${n}</td>${l?`<td class="n">${g(a,k)}</td>`:""}<td class="n">${g(b,k)}</td></tr>`).join("")}</table>`}
function diffChart(id,c){const a=c.初步方案,b=c.方案,l=limited(c),D=r=>r.可以参与?r.日前.曲线.购电.map((v,i)=>+(v-r.日前.曲线_不参与.购电[i]).toFixed(3)):Array(24).fill(0),s=[];
 if(l)s.push(B("限制前",D(a),C.前));s.push(B(l?"限制后":"响应方案",D(b),C.后),...win(DAY));mk(id,opt(H24,2,s,{yAxis:axY("购电变化/kW")}))}
function w3(W,c){const b=c.方案;W.innerHTML=`<div class="grid c2 fill">${card(limited(c)?"生产限制前后的方案":"日前响应方案",`${c.初步方案.可以参与?cmpTable(c):""}${b.可以参与?"":`<div class="note">${b.能力.逐时.filter(x=>x.原因).map(x=>hr(x.小时)+E(x.原因)).join("<br>")}</div>`}`,{c:"scroll",r:"9月24日"})}
 ${card("参与响应后的购电变化",`${c.初步方案.可以参与?'<div class="chart" id="gd"></div>':""}<div class="say">${E(c.说明.文字)}</div>`,{r:"与不参与相比"})}</div>
 <div class="bar"><button class="b g" id="tod">查看完整调度计划</button><button class="b" data-n="3">${c.等待==="负责人决定"?"下一步：应邀审批":"查看审批结果"}</button></div>`;
 on("#tod",()=>{tab="日前";go("dispatch")});if(c.初步方案.可以参与)diffChart("#gd",c)}
function w4(W,c){const b=c.方案,q=c.等待==="负责人决定",z=c.决定;
 W.innerHTML=`<div class="grid c2 fill">${card("应邀反馈单",`${kv([["邀约编号",E(c.解析.字段.编号.值||"—")],["响应日期",E(c.邀约.响应日)],...b.能力.逐时.map(x=>[hr(x.小时),x.参与?"响应 "+f(x.可削减功率,2)+" kW":"不参与响应"]),["生产限制",E(limTxt(c)||"无")],b.可以参与&&["申报响应电量",f(b.日前.削减电量,2)+" kWh"],b.可以参与&&["预计响应收益",f(b.日前.预计响应收益)+" 元","hi"]])}${b.可以参与?'<h2 style="margin-top:10px">参与响应后的购电变化</h2><div class="chart" id="ge"></div>':`<div class="note">可削减功率低于邀约下限${f(c.邀约.功率下限,0)} kW，不满足参与条件。</div>`}`,{c:"scroll"})}
 ${card("应邀审批",q?`<div class="row" style="margin-top:0">${person("负责")}</div><label class="sub" style="margin-top:12px" for="o">审批意见</label><textarea id="o" style="min-height:90px"></textarea><div class="row"><button class="b" data-d="参与" ${b.可以参与?"":"disabled"}>同意参与，提交反馈</button><button class="b g" data-d="不参与">不参与</button>${c.初步方案.可以参与?'<button class="b g" data-d="退回">退回生产确认</button>':""}</div>`
 :`${kv([["审批结果",z.决定==="参与"?"同意参与，已提交反馈":"不参与"],["审批人",E(z.人)],["审批意见",E(z.意见||"无")]])}<div class="row" style="margin-top:auto">${adv()}<button class="b g" id="tor">查看应邀决策单</button></div>`,{r:"能源管理负责人"})}</div>`;
 if(b.可以参与)diffChart("#ge",c);on("#tor",()=>{doc="decision";go("reports")});$$("[data-d]").forEach(e=>e.onclick=()=>{who.负责=P();act("负责人决定",{人:P(),决定:e.dataset.d,意见:$("#o").value},x=>x.等待==="写现场说明"?1:3,"正在提交……")})}
function w5(W,c){if(!c.结果||c.等待==="等待核算"){const t=bd.时刻;W.innerHTML=card(t<"2026-09-24"?"等待响应日":t<"2026-09-25"?"响应日运行中":"等待核算",`<p>${t<"2026-09-24"?"应邀反馈已提交，9月24日按批准方案执行。":t<"2026-09-25"?"9月24日运行结束后汇总执行结果。":"执行结果已汇总，9月25日上午进行核算。"}</p><div>${adv()}</div>`);return}
 const x=c.结果.执行,p=c.方案.日前,a=x.不参与,b=x.参与,q=c.等待==="确认核算",K=(n,v,u,s)=>`<div class="card kpi"><span>${n}</span><b>${v}</b><em>${u}</em><span>${s}</span></div>`;
 W.innerHTML=`<div class="grid c4">${K("响应收益",f(x.响应收益),"元","日前预计 "+f(p.预计响应收益))}${K("响应补偿",f(x.响应补偿),"元","日前预计 "+f(p.预计响应补偿))}${K("费用节约",f(x.费用节约),"元","日前预计 "+f(p.预计费用节约))}${K("减排",f(x.减排),"kg CO₂","日前预计 "+f(p.预计减排))}</div>
 <div class="grid" style="grid-template-columns:minmax(0,1fr)">${card("响应执行情况",`<table><tr><th>时段</th><th class="n">基线负荷</th><th class="n">原负荷</th><th class="n">主动削减</th><th class="n">削减后负荷</th><th class="n">比基线低</th><th class="n">结算电量</th><th class="n">补偿/元</th></tr>${x.逐时结算.map(y=>`<tr><td class="t">${E(y.时段)}</td><td class="n">${f(y.基线)}</td><td class="n">${f(y.原负荷)}</td><td class="n">${f(y.计划削减)}</td><td class="n">${f(y.响应后负荷)}</td><td class="n">${f(y.实际响应)}</td><td class="n">${f(y.计费电量)}</td><td class="n">${f(y.补偿_基线)}</td></tr>`).join("")}</table><p class="sub">功率单位kW，电量单位kWh。“主动削减”就是协议响应量，不超过可削减功率上限。“比基线低”还包括当天负荷本来就低于基线的部分，这部分不计补偿。最终补偿以公示结果为准。</p>`,{c:"scroll",r:"9月24日"})}
 ${card("参与和不参与的比较",`<table><tr><th>项目</th><th class="n">不参与</th><th class="n">参与</th><th class="n">差值</th></tr>${[["运行费用/元","费用"],["购电量/kWh","购电量"],["上网电量/kWh","上网电量"],["碳排放/kg CO₂","碳排放"],["绿电占比/%","绿电占比"],["光伏消纳率/%","光伏消纳率"]].map(([n,k])=>`<tr><td>${n}</td><td class="n">${f(a[k])}</td><td class="n">${f(b[k])}</td><td class="n">${a[k]==null||b[k]==null?"—":f(b[k]-a[k])}</td></tr>`).join("")}</table>${x.减排<1&&b.上网电量-a.上网电量>1?'<div class="note">响应时段光伏有余电上网，减少的用电转为多上网，购电量没有减少，因此减排接近0。</div>':""}
 <div class="row" style="margin-top:auto">${q?person("负责")+'<button class="b" id="ok5">确认核算结果</button>':`<span class="ok">核算已确认</span><button class="b" id="tor">查看响应核算单</button>`}<button class="b g" id="tod">查看运行偏差</button></div>`,{c:"scroll"})}</div>`;
 on("#ok5",()=>{who.负责=P();act("确认核算",{人:P()},()=>4)});on("#tod",()=>{tab="偏差";go("dispatch")});on("#tor",()=>{doc="settle";go("reports")})}

/* ---------- 右侧两个窗口：AI 能源助手（只看园区数据）、政策标准查询（只看文件） ---------- */
const HINT={monitor:["现在哪些设备的数据有异常？","现在电主要用在哪里？"],overview:["昨天的运行费用由哪几部分组成？","现在储能还有多少电？"],forecast:["光伏什么时候降得最快？","明天预计发多少电？"],dispatch:["储能安排在什么时候充电？","到现在为止偏差有多大？"],work:["15点到16点为什么不响应？","9月24日预计响应收益是多少？"],reports:["为什么执行后减排变少了？","执行后响应收益是多少？"]};
const DOCQ=["福建省需求响应补贴怎么算？","需求响应的邀约流程是什么？","大工业用户的基线负荷怎么算？","工业绿色微电网有哪些建设要求？"];
function drawer(k){const o=!!k,was=side;if(o)side=k;$("#dr").classList.toggle("open",o);$("#dr").toggleAttribute("inert",!o);$("#ai").classList.toggle("on",k==="ai");$("#pd").classList.toggle("on",k==="doc");if(!o){$(was==="ai"?"#ai":"#pd").focus();return}
 $("#dt").textContent=k==="ai"?"AI 能源助手":"政策标准查询";$("#dr").setAttribute("aria-label",$("#dt").textContent);$("#aq").placeholder=k==="ai"?"问园区的运行、预测、调度或需求响应":"问国家、福建省或行业的政策标准";talk();$("#aq").focus();load(k)}
async function load(k){try{const id=cid();const v=await api(k==="ai"?"/api/assistant?cid="+encodeURIComponent(id):"/api/policy");if(k==="doc"||id===cid())intro[k]=v;if(side===k)talk()}catch(e){err(e)}}
function hello(){const v=intro[side];if(!v)return'<div class="a">正在打开……</div>';
 if(side==="ai")return`<div class="a"><p>你好，我是${PARK}的AI能源助手。</p><p>现在是${E(bd.时刻)}。${E(v.方案)}</p><p>你可以问我园区当天的运行、源荷预测、优化调度和需求响应的情况。我按当前方案和现在已有的数据回答。</p><details class="tl"><summary>我能查询的 ${v.工具.length} 类数据</summary>${v.工具.map(t=>`<div><b>${E(t.名称)}</b><span>${E(t.内容)}</span></div>`).join("")}</details></div>`;
 return`<div class="a"><p>你好，这里可以查国家、福建省和行业的能源政策、标准，回答会给出文件名、页码和原文。</p><details class="tl"><summary>已收录 ${v.类别.reduce((a,x)=>a+x.文件.length,0)} 份文件</summary>${v.类别.map(t=>`<div><b>${E(t.名称)}</b>${t.文件.map(x=>`<span>${E(x)}</span>`).join("")}</div>`).join("")}</details></div>`}
const ansAI=a=>`${a.工具.length?`<div class="used">已查询：${a.工具.map(E).join("、")}</div>`:""}<p>${E(a.回答)}</p>${a.转==="政策"?'<button class="b g" data-doc>到政策标准查询里查</button>':a.转==="工作台"?'<button class="b g" data-wk>打开需求响应工作台</button>':""}${a.指标.length?`<details class="src"><summary>数据来源（${a.指标.length}项）</summary>${a.指标.map(x=>`<div>${E(x.名称)}（${E(x.范围)}）：${E(x.值)} ${E(x.单位)}<br><span>${E(x.口径)}</span></div>`).join("")}</details>`:""}`;
const ansDoc=a=>`<p>${E(a.回答)}</p>${a.资料.length?`<div class="src"><b>原文</b>${a.资料.map(x=>`<details><summary>《${E(x.文件)}》${x.页?"第"+x.页+"页":""}</summary><span>${E(x.内容)}</span></details>`).join("")}<em>文件是否现行有效还没有核实，引用前请查原文。</em></div>`:""}`;
function talk(){const ai=side==="ai",c=talks[side];$("#al").innerHTML=hello()+c.map(m=>`<div class="q">${E(m.问)}</div><div class="a">${m.答?(ai?ansAI:ansDoc)(m.答):m.错?E(m.错):ai?"正在查询园区数据……":"正在查找文件……"}</div>`).join("");$("#al").scrollTop=c.length?1e6:0;
 $("#ah").innerHTML=(ai?HINT[page]:c.length?DOCQ.slice(0,2):DOCQ).map(t=>`<button>${E(t)}</button>`).join("");$$("#ah button").forEach(b=>b.onclick=()=>ask(b.textContent));
 $$("[data-doc]").forEach(b=>b.onclick=()=>{const m=talks.ai.filter(m=>m.答&&m.答.转==="政策").pop();drawer("doc");if(m)ask(m.问)});$$("[data-wk]").forEach(b=>b.onclick=()=>{drawer("");go("work")})}
async function ask(t){t=t.trim();const k=side,c=talks[k];if(!t||c.some(m=>!m.答&&!m.错))return;const last=c[c.length-1],m={问:t};c.push(m);$("#aq").value="";talk();
 try{m.答=await api(k==="ai"?"/api/ask":"/api/policy",{问题:t,cid:cid(),上一问:last?last.问:""})}catch(e){m.错=e.message}if(c===talks[side]&&k===side)talk()}

/* ---------- 5 报告中心 ---------- */
async function reports(M){const c=cur,has=k=>c&&(k==="decision"?c.决定&&c.决定.决定!=="退回"&&c.等待!=="负责人决定":k==="settle"?c.结果&&ended(c):true);
 M.innerHTML=`<div class="grid fill" data-rep style="grid-template-columns:minmax(230px,300px) minmax(0,1fr)">${card("响应记录",`<table class="list">${cases.map(x=>`<tr data-c="${E(x.编号)}" tabindex="0" class="${c&&c.编号===x.编号?"on":""}"><td>9月24日削峰响应<br><span class="sub">${E(x.状态.replace("结束：",""))}　编号${E(x.编号.slice(-4))}</span></td></tr>`).join("")||'<tr><td class="sub">还没有记录</td></tr>'}</table>`,{c:"scroll"})}
 <section class="card col"><div class="bar" style="margin-bottom:10px"><div class="seg">${[["decision","应邀决策单"],["settle","响应核算单"],["log","办理记录"],["data","数据表"]].map(([k,n])=>`<button data-r="${k}" class="${doc===k?"on":""}">${n}</button>`).join("")}</div>${doc!=="log"&&doc!=="data"&&has(doc)?'<button class="b" id="dl">下载Word</button>':""}</div><div class="scroll fill" id="pp" style="min-height:0"></div></section></div>`;
 $$("[data-c]").forEach(r=>{r.onclick=()=>run(async()=>{cur=await api("/api/cases/"+r.dataset.c);talks.ai=[];intro.ai=null;which="";view=Math.min(stage(cur),4);await refresh()});r.onkeydown=e=>{if(e.key==="Enter")r.click()}});$$("[data-r]").forEach(b=>b.onclick=()=>{doc=b.dataset.r;draw()});on("#dl",()=>run(()=>down(doc),"正在生成……"));
 const B0=$("#pp");if(doc==="data")return tables(B0);if(!c){B0.innerHTML='<p class="sub">还没有办理需求响应。</p>';return}
 if(doc==="log"){B0.innerHTML=`<table><tr><th>时间</th><th>处理人</th><th>内容</th></tr>${c.记录.filter(x=>x.时间<=bd.时刻).map(x=>`<tr><td class="t">${E(x.时间)}</td><td class="t">${E(x.谁)}</td><td>${E(x.事)}</td></tr>`).join("")}</table>`;return}
 if(!has(doc)){B0.innerHTML=`<p class="sub">${doc==="decision"?"应邀审批完成后生成。":"9月25日确认核算后生成。"}</p>`;return}
 try{const id=c.编号,k=doc,d=await api(`/api/cases/${id}/preview/${k}`);if(!B0.isConnected||doc!==k||cid()!==id)return;
  B0.innerHTML=`<div class="paper">${d.map(x=>x.类==="表"?`<table>${x.行.map((r,i)=>`<tr>${r.map(v=>i?`<td>${E(v)}</td>`:`<th>${E(v)}</th>`).join("")}</tr>`).join("")}</table>`:x.类==="标题"?`<h3>${E(x.文)}</h3>`:x.类==="小标题"?`<h4>${E(x.文)}</h4>`:`<p>${E(x.文)}</p>`).join("")}</div>`}catch(e){err(e)}}
/** 数据库里的8张表。行数和最新时间随模拟时间变化，点表名看最近写入的行。 */
let tname="日内滚动执行";
async function tables(B0){if(tables.h)B0.innerHTML=tables.h;try{const id=cid(),d=await api(`/api/tables?cid=${encodeURIComponent(id)}&name=${encodeURIComponent(tname)}`);if(!B0.isConnected||doc!=="data"||id!==cid())return;
 const v=x=>x==null?"—":typeof x==="number"?(Number.isInteger(x)?x:f(x,2)):E(x);
 tables.h=B0.innerHTML=`<p class="sub">平台数据库（SQLite），本次办理编号 ${E(d.编号)}。当前平台时间 ${E(bd.时刻)}。</p><table class="list"><tr><th>数据表</th><th>内容</th><th class="n">行数</th><th>数据最新到</th><th>最近写入</th></tr>${d.表.map(t=>`<tr data-tb="${E(t.名称)}" tabindex="0" class="${t.名称===tname?"on":""}"><td class="t">${E(t.名称)}</td><td>${E(t.用途)}</td><td class="n">${t.行数}</td><td class="t">${E(t.最新||"—")}</td><td class="t">${E(t.写入||"—")}</td></tr>`).join("")}</table>
 <h2 style="margin-top:14px">${E(tname)}</h2><div style="overflow:auto"><table><tr>${d.列.map(x=>`<th class="t">${E(x)}</th>`).join("")}</tr>${d.行.map(r=>`<tr>${r.map(x=>`<td class="t">${v(x)}</td>`).join("")}</tr>`).join("")||'<tr><td class="sub">还没有数据</td></tr>'}</table></div>`;
 $$("[data-tb]").forEach(b=>{b.onclick=()=>{tname=b.dataset.tb;tables(B0)};b.onkeydown=e=>{if(e.key==="Enter")b.click()}})}catch(e){err(e)}}
async function down(k){const r=await fetch(`/api/cases/${cur.编号}/report/${k}`);if(!r.ok)throw Error((await r.json().catch(()=>({}))).错误||"没有生成成功");
 const a=document.createElement("a");a.href=URL.createObjectURL(await r.blob());a.download=decodeURIComponent((r.headers.get("content-disposition")||"").split("''")[1]||"报告.docx");a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5e3)}
boot();
