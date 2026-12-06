(function(){const N=__N__,F=__F__,TOT=__TOT__;let PL=null,LV=[];
const E=s=>String(s||"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const nz=s=>String(s||"").normalize("NFD").replace(/[̀-ͯ]/g,"").toLowerCase().trim();
function url(x){if(!PL)return null;const t=nz(x.j).split(/\s+/).filter(Boolean);if(!t.length)return null;
  let c=PL.filter(p=>{const w=nz(p[0]).split(/\s+/);return t.every(y=>w.includes(y))});
  if(c.length>1&&x.u){const c2=c.filter(p=>nz(p[2]).includes(nz(x.u))||nz(x.u).includes(nz(p[2])));if(c2.length)c=c2}
  return c.length===1?c[0][1]:null}
const lk=x=>{const u=url(x);return u?`<a href="${u}">${E(x.j)}</a>`:E(x.j)};
const rd=x=>Math.floor((x.p-1)/10)+1;
function draw(){const P=LV.slice().sort((a,b)=>a.p-b.p),L=P[P.length-1];
  const dl=document.getElementById("dl-last"),sh=document.getElementById("dl-share");
  if(L&&dl){dl.innerHTML=`<div class="champb"><span>${window.DRAFT_PRUEBA?"PRUEBA · ":""}Última selección · #${L.p} · ronda ${rd(L)} · ${E(N[L.k]||L.k)}</span><b>${E(L.j)}</b><span style="margin-top:4px">${E([L.o,L.u].filter(Boolean).join(" · "))}</span></div>`;sh.style.display=""}
  const G={};P.forEach(x=>{const u=x.u||"Sin equipo";(G[u]=G[u]||[]).push(x)});
  const es=document.getElementById("dl-esc");
  if(es&&P.length){es.hidden=false;es.querySelector("tbody").innerHTML=Object.entries(G).sort((a,b)=>b[1].length-a[1].length||a[0].localeCompare(b[0])).map(([u,l])=>`<tr><td class="tm"><b>${E(u)}</b></td><td class="num">${l.length}</td><td class="tm" style="white-space:normal">${l.map(x=>lk(x)+` <small style="color:var(--muted)">#${x.p}</small>`).join(", ")}</td></tr>`).join("")}
  const rs=document.getElementById("dl-res");
  if(rs&&P.length>=TOT){const B={};P.forEach(x=>{(B[x.k]=B[x.k]||[]).push(x)});rs.hidden=false;
    rs.querySelector("tbody").innerHTML=Object.entries(B).map(([k,l])=>`<tr><td class="tm"><b>${E(N[k]||k)}</b></td><td class="tm" style="white-space:normal">${l.map(x=>"#"+x.p+" "+lk(x)+` <small style="color:var(--muted)">${E([x.o,x.u].filter(Boolean).join(" · "))}</small>`).join("<br>")}</td></tr>`).join("")}
  document.querySelectorAll("tr[data-pick]").forEach(tr=>{const x=P.find(y=>y.p==tr.dataset.pick);const c=tr.querySelector(".dimg");
    if(c)c.innerHTML=x?`<button type="button" class="shb" data-img="${x.p}" aria-label="Imagen de la selección ${x.p}" title="Descargar imagen" style="padding:4px 8px">&#8595;</button>`:"";
    if(x){const dj=tr.querySelector(".dj");if(dj&&!dj.querySelector("a")){const u=url(x);if(u)dj.innerHTML=lk(x)}}})}
function img(x){return new Promise(res=>{const W=1080,H=1350,c=document.createElement("canvas");c.width=W;c.height=H;const g=c.getContext("2d");
  g.fillStyle="#0f1411";g.fillRect(0,0,W,H);g.fillStyle="#3DBE73";g.fillRect(0,0,W,14);g.textAlign="center";
  const T=(t,y,sz,col,wt)=>{wt=wt||800;g.fillStyle=col;let s=sz;g.font=wt+" "+s+"px system-ui,Arial,sans-serif";while(g.measureText(t).width>W-120&&s>20){s-=2;g.font=wt+" "+s+"px system-ui,Arial,sans-serif"}g.fillText(t,W/2,y)};
  T("DRAFT LFA 2027",110,54,"#3DBE73");T("SELECCIÓN #"+x.p+" · RONDA "+rd(x),180,40,"#cfd6d1",700);
  const fin=()=>{T((F[x.k]||N[x.k]||x.k).toUpperCase(),720,48,"#ffffff");T(x.j,860,84,"#ffffff");T([x.o,x.u].filter(Boolean).join(" · "),950,42,"#cfd6d1",600);
    T("ligamayorunofficial.com/lfa/draft",H-70,32,"#3DBE73",700);c.toBlob(b=>res(b),"image/png")};
  const im=new Image();im.onload=()=>{g.imageSmoothingEnabled=false;g.drawImage(im,W/2-200,240,400,400);fin()};im.onerror=fin;im.src="/img/lfa/"+x.k+".png"})}
async function act(btn){const p=btn.dataset.img||btn.dataset.sh;const x=p==="last"?LV.slice().sort((a,b)=>b.p-a.p)[0]:LV.find(y=>y.p==p);if(!x)return;
  const b=await img(x);const f="draft-lfa-2027-pick-"+x.p+".png";
  if(btn.dataset.sh&&navigator.share){try{const fl=new File([b],f,{type:"image/png"});const d={title:"Draft LFA 2027 · #"+x.p+" "+x.j,url:location.href.split("?")[0]};
    if(navigator.canShare&&navigator.canShare({files:[fl]}))d.files=[fl];await navigator.share(d);return}catch(e){}}
  const a=document.createElement("a");a.href=URL.createObjectURL(b);a.download=f;document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},500)}
document.addEventListener("click",e=>{const b=e.target.closest("[data-img],[data-sh]");if(b){e.preventDefault();act(b)}});
function upd(){LV=window.DRAFT_LIVE||[];if(LV.length&&!PL){PL=[];fetch("/lfa/draft/jugadores.json").then(r=>r.json()).then(j=>{PL=j;draw()}).catch(()=>{})}draw()}
addEventListener("draftlive",upd);if(window.DRAFT_LIVE)upd()})();
