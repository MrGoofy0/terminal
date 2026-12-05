(() => {
const cfg=window.GT_CONFIG,tabsEl=document.getElementById("tabs"),frame=document.getElementById("terminal"),count=document.getElementById("count"),notice=document.getElementById("notice"),add=document.getElementById("addBtn"),close=document.getElementById("closeBtn"),rename=document.getElementById("renameBtn");
let tabs=[],active=null;
async function api(path,options={}){const r=await fetch(path,{credentials:"same-origin",...options,headers:{"Content-Type":"application/json","X-CSRF-Token":cfg.csrf,...(options.headers||{})}});const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.error||"Request failed");return d}
function say(s){notice.textContent=s||""}
function render(){tabsEl.replaceChildren();tabs.forEach(t=>{const b=document.createElement("button");b.className="tab"+(t.id===active?" active":"");b.textContent=t.title;b.setAttribute("role","tab");b.setAttribute("aria-selected",String(t.id===active));b.onclick=()=>{active=t.id;render();say("")};tabsEl.append(b)});const t=tabs.find(x=>x.id===active);if(t&&frame.dataset.tab!==t.id){frame.src=t.url;frame.dataset.tab=t.id}count.textContent=tabs.length+" / "+cfg.maxTabs+" sessions";add.disabled=tabs.length>=cfg.maxTabs;close.disabled=tabs.length<=1;rename.disabled=!t}
async function refresh(){const d=await api("/api/tabs");tabs=d.tabs;if(!tabs.some(t=>t.id===active))active=tabs[0]?.id||null;render()}
add.onclick=async()=>{try{const d=await api("/api/tabs",{method:"POST",body:JSON.stringify({title:"Terminal"})});tabs.push(d.tab);active=d.tab.id;render()}catch(e){say(e.message)}};
rename.onclick=async()=>{const t=tabs.find(x=>x.id===active);if(!t)return;const title=prompt("New tab name:",t.title);if(title===null)return;try{const d=await api("/api/tabs/"+t.id,{method:"PATCH",body:JSON.stringify({title})});Object.assign(t,d.tab);render()}catch(e){say(e.message)}};
close.onclick=async()=>{const t=tabs.find(x=>x.id===active);if(!t||!confirm("Close this terminal session? Its shell will end."))return;try{await api("/api/tabs/"+t.id,{method:"DELETE"});tabs=tabs.filter(x=>x.id!==t.id);active=tabs[0]?.id||null;frame.removeAttribute("src");delete frame.dataset.tab;render()}catch(e){say(e.message)}};
refresh().catch(e=>say(e.message));
})();
