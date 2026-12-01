/* Guide behaviors: collapsing, link reveal, rule hover text, copy buttons, long comments. Extracted from guide-mockup.html v6. */
/* Sections: wrap everything after the heading so the heading can collapse it. */
document.querySelectorAll(".wrap > section[id]").forEach(sec=>{
  const h=sec.querySelector(":scope > h2"); if(!h) return;
  const body=document.createElement("div"); body.className="cb sbody";
  while(h.nextSibling) body.appendChild(h.nextSibling);
  sec.appendChild(body); sec.dataset.c="";
  const btn=document.createElement("button"); btn.type="button"; btn.className="tgl"; btn.setAttribute("aria-expanded","true");
  btn.innerHTML='<span class="chev" aria-hidden="true"></span>'+h.innerHTML+'<span class="hint">collapsed</span>';
  h.innerHTML=""; h.appendChild(btn);
});

/* Collapsing: everything starts open except generated and lock files; what you collapse is remembered per PR and commit, so a new commit opens everything again. */
const KEY="pr-review:v2:"+document.body.dataset.stateKey;
let state={};
try{state=JSON.parse(localStorage.getItem(KEY)||"{}")||{}}catch(e){}
const persist=()=>{try{localStorage.setItem(KEY,JSON.stringify(state))}catch(e){}};
const parts=new Map();
function setOpen(el,open,save=true){
  const p=parts.get(el); if(!p) return;
  p.body.hidden=!open; p.btn.setAttribute("aria-expanded",String(open)); el.classList.toggle("collapsed",!open);
  if(save){state[el.id]=open; persist();}
}
document.querySelectorAll("[data-c]").forEach(el=>{
  const body=el.querySelector(":scope > .cb"), btn=el.querySelector(".tgl"); if(!body||!btn) return;
  body.id=el.id+"-body"; btn.setAttribute("aria-controls",body.id);
  parts.set(el,{btn,body});
  btn.addEventListener("click",e=>{ if(e.target.closest("a")) return; setOpen(el,btn.getAttribute("aria-expanded")==="false"); });
  if(!(el.id in state ? state[el.id] : !("startClosed" in el.dataset))) setOpen(el,false,false);
});
/* Any link to something collapsed, or inside something collapsed, opens it first so the jump lands on visible content. */
function reveal(t){ while(t){ if(parts.has(t)&&t.classList.contains("collapsed")) setOpen(t,true); t=t.parentElement; } }
document.addEventListener("click",e=>{
  const a=e.target.closest('a[href^="#"]'); if(!a||a.getAttribute("href").length<2) return;
  const t=document.getElementById(a.getAttribute("href").slice(1)); if(!t) return;
  reveal(t);
  if(t.hidden) t.hidden=false;
},true);
document.querySelectorAll("[data-all]").forEach(b=>b.addEventListener("click",()=>{
  const open=b.dataset.all==="open"; parts.forEach((_,el)=>setOpen(el,open));
}));

/* Rule tags show the rule's text on hover; the rules section has the full entry. */
document.querySelectorAll('a.ref[href^="#rule-"]').forEach(a=>{
  const r=document.querySelector(a.getAttribute("href")+" .rt"); if(r) a.title=r.textContent;
});

/* Copy icon on each suggested comment. */
const ICON_COPY='<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="8" y="2" width="8" height="4" rx="1" fill="none"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2" fill="none"/></svg>';
const ICON_DONE='<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12" fill="none"/></svg>';
document.querySelectorAll(".suggest").forEach(s=>{
  const b=document.createElement("button"); b.type="button"; b.className="copy"; b.innerHTML=ICON_COPY;
  b.setAttribute("aria-label","Copy suggested comment"); b.title="Copy";
  b.addEventListener("click",()=>{
    const t=s.querySelector("p").textContent;
    (navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(()=>{
      b.innerHTML=ICON_DONE; b.classList.add("done"); b.title="Copied";
      setTimeout(()=>{b.innerHTML=ICON_COPY; b.classList.remove("done"); b.title="Copy";},1500);
    }).catch(()=>{b.title="Couldn't copy; select the text instead"});
  });
  s.appendChild(b);
});

/* Long comments clamp to a few lines; long threads hide the middle replies. */
document.querySelectorAll(".msg .more").forEach(b=>b.addEventListener("click",()=>{
  const t=b.previousElementSibling, open=t.classList.toggle("clamp")===false;
  b.textContent=open?"Show less":"Show the full comment";
}));
document.querySelectorAll(".earlier").forEach(b=>b.addEventListener("click",()=>{
  let n=b.nextElementSibling; while(n&&n.classList.contains("earlier-msg")){ n.hidden=false; n=n.nextElementSibling; }
  b.remove();
}));

/* Dismiss and Undo copy a sentence to paste to Claude; review_dismiss writes the file. */
document.querySelectorAll(".dismiss").forEach(b=>b.addEventListener("click",e=>{
  e.stopPropagation();
  const cmd=b.dataset.cmd, undo=cmd.startsWith("undo"), t=document.createElement("div");
  t.className="toast"; t.setAttribute("role","status");
  const show=(text,ms)=>{t.textContent=text; document.body.appendChild(t); setTimeout(()=>t.remove(),ms);};
  (navigator.clipboard?navigator.clipboard.writeText(cmd):Promise.reject()).then(()=>
    show(undo?"Copied. Paste it to Claude to bring the finding back.":"Copied “"+cmd.trim()+"”. Paste it to Claude and add your reason.",3200)
  ).catch(()=>show("Tell Claude: "+cmd+(undo?"":"{your reason}"),6000));
}));
