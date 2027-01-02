---
title: Deals Board
---

# <span id="title">Deals Board</span>

<div style="font-size:22px;margin:8px 0">
<a href="#" onclick="setLang('en');return false">🇺🇸</a> ·
<a href="#" onclick="setLang('zh');return false">🇨🇳</a> ·
<a href="#" onclick="setLang('es');return false">🇪🇸</a>
</div>
<p id="intro"></p>

<input id="q" type="search" placeholder="Search…" style="width:100%;padding:12px;font-size:16px;border:1px solid #ccc;border-radius:10px;margin:12px 0">
<div id="tags" style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px"></div>
<div id="count" style="color:#666;margin-bottom:8px"></div>
<div id="list"></div>

⭐ <a id="star" href="https://github.com/ynorvo/muse-skills">Star the GitHub repo</a>

<script>
const I18N={
 en:{title:'Deals Board',intro:'Search verified US deals, freebies and sweepstakes. Filter by tag. Updated Tue/Thu/Sat; amounts tax excluded.',search:'Search…',all:'All',ends:'Ends',star:'Star the GitHub repo if this saves you money',err:'Could not load deals. Please reload the page.'},
 zh:{title:'羊毛党看板',intro:'搜索已核实的美国优惠、免费活动和抽奖，按标签过滤。每周二/四/六更新，金额不含税。',search:'搜索…',all:'全部',ends:'截止',star:'如果帮你省了钱，给 GitHub 仓库点个 star',err:'优惠加载失败，请刷新页面重试。'},
 es:{title:'Tablero de ofertas',intro:'Busca ofertas, regalos y sorteos verificados en EE. UU. Filtra por etiqueta. Actualizado mar/jue/sáb; precios sin impuestos.',search:'Buscar…',all:'Todo',ends:'Vence',star:'Dale una estrella al repositorio si te ahorra dinero',err:'No se pudieron cargar las ofertas. Recarga la página.'}};
const LANGS=['en','zh','es'];
const LANG_KEY='board-lang';
let lang=(()=>{const q=new URLSearchParams(location.search).get('lang');if(LANGS.includes(q))return q;try{const s=localStorage.getItem(LANG_KEY);if(LANGS.includes(s))return s}catch(e){}return 'en'})(),activeTag='',loadError=false;
let ITEMS=[];let cats=[];
function esc(v){return String(v==null?'':v).replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]))}
Promise.all([0,1,2].map(n=>fetch('items'+n+'.json').then(r=>{if(!r.ok)throw new Error(r.status);return r.json()}))).then(parts=>{ITEMS=parts.flat();cats=[...new Set(ITEMS.map(i=>i.cat_en))];setLang(lang,false)}).catch(()=>{loadError=true;setLang(lang,false)});
function catLabel(c){const it=ITEMS.find(i=>i.cat_en===c);return it?(lang==='zh'?it.cat_zh:lang==='es'?it.cat_es:it.cat_en):c}
function setLang(l,syncUrl=true){
  if(!LANGS.includes(l))l='en';
  lang=l;
  try{localStorage.setItem(LANG_KEY,l)}catch(e){}
  if(syncUrl){const u=new URL(location.href);if(l==='en')u.searchParams.delete('lang');else u.searchParams.set('lang',l);history.replaceState(null,'',u)}
  document.documentElement.lang=l;document.querySelector('main').setAttribute('lang',l);
  document.getElementById('title').textContent=I18N[l].title;
  document.getElementById('intro').textContent=I18N[l].intro;
  document.getElementById('q').placeholder=I18N[l].search;
  document.getElementById('star').textContent=I18N[l].star;
  render()
}
function chip(label,val){const b=document.createElement('button');b.textContent=label;b.dataset.tag=val;b.setAttribute('aria-pressed',activeTag===val?'true':'false');b.style.cssText='padding:6px 14px;border-radius:999px;border:1px solid #999;background:'+(activeTag===val?'#2563eb':'transparent')+';color:'+(activeTag===val?'#fff':'inherit');b.onclick=()=>{activeTag=val;render()};return b}
function render(){
  const tagsEl=document.getElementById('tags');const hadTagFocus=tagsEl.contains(document.activeElement);tagsEl.innerHTML='';
  const listEl=document.getElementById('list');
  if(loadError){document.getElementById('count').textContent='';listEl.innerHTML='<p style="color:#b00020">'+esc(I18N[lang].err)+'</p>';return}
  tagsEl.appendChild(chip(I18N[lang].all,''));
  cats.forEach(c=>tagsEl.appendChild(chip(catLabel(c),c)));
  if(hadTagFocus){const btn=[...tagsEl.children].find(b=>b.dataset.tag===activeTag)||tagsEl.querySelector('button');if(btn)btn.focus()}
  const q=document.getElementById('q').value.toLowerCase();
  const rows=ITEMS.filter(i=>(!activeTag||i.cat_en===activeTag)&&(!q||(i.title+' '+i.title_zh+' '+i.title_es+' '+i.desc+' '+i.desc_zh+' '+i.desc_es).toLowerCase().includes(q)))
    .sort((a,b)=>(a.ends?0:1)-(b.ends?0:1)||(a.ends||'').localeCompare(b.ends||''));
  document.getElementById('count').textContent=rows.length+' / '+ITEMS.length;
  listEl.innerHTML=rows.map(i=>{
    const t=lang==='zh'?i.title_zh:lang==='es'?i.title_es:i.title;
    const d=lang==='zh'?i.desc_zh:lang==='es'?i.desc_es:i.desc;
    const fb=i.fallback_en||[];
    const tl=lang!=='en'&&fb.includes(lang==='zh'?'title_zh':'title_es')?' lang="en"':'';
    const dl=lang!=='en'&&fb.includes(lang==='zh'?'desc_zh':'desc_es')?' lang="en"':'';
    return '<div style="border:1px solid #ddd;border-radius:12px;padding:12px 16px;margin-bottom:10px">'+
    '<div style="font-size:12px;color:#2563eb">'+esc(catLabel(i.cat_en))+(i.ends?' · '+esc(I18N[lang].ends)+': '+esc(i.ends):'')+'</div>'+
    '<a href="'+esc(i.link)+'" style="font-size:17px;font-weight:600;text-decoration:none"'+tl+'>'+esc(t)+'</a>'+
    (d?'<div style="color:#555;margin-top:4px"'+dl+'>'+esc(d)+'</div>':'')+'</div>'}).join('');
}
document.getElementById('q').addEventListener('input',render);
setLang(lang,false);
</script>
