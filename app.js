'use strict';
const $=id=>document.getElementById(id);
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n};
const link=(text,url)=>{const a=el('a',text);a.href=url;return a};
let publications=SITE_DATA.publications.map(x=>({...x}));
const norm=s=>String(s||'').toLowerCase().trim();
const doiKey=s=>norm(s).replace(/^https?:\/\/(dx\.)?doi\.org\//,'');
const isTETCI=p=>doiKey(p.doi)==='10.1109/tetci.2026.3738678';
function render(){
 const y=$('year'),old=y.value;y.replaceChildren(el('option','All'));[...new Set(publications.map(p=>p.year).filter(Boolean))].sort((a,b)=>b-a).forEach(v=>y.append(el('option',String(v))));if([...y.options].some(o=>o.value===old))y.value=old;
 const q=norm($('search').value),type=$('type').value,year=y.value,index=$('index').value;
 const list=publications.filter(p=>(type==='All'||p.type===type)&&(year==='All'||String(p.year)===year)&&(index==='All'||(isTETCI(p)&&['SCIE','Scopus'].includes(index))||String(p.indexing||'').split(',').map(s=>s.trim().toLowerCase()).includes(index.toLowerCase()))&&norm([p.title,p.authors,p.doi,p.venue].join(' ')).includes(q)).sort((a,b)=>(b.year||0)-(a.year||0));
 $('publist').replaceChildren();
 let lastYear=null;for(const p of list){if(p.year!==lastYear){$('publist').append(el('h2',String(p.year||'Year unavailable'),'pub-year'));lastYear=p.year;}const a=el('article'),tags=el('div');tags.append(el('span',p.type,'tag'),el('span',String(p.year||'Year unavailable'),'tag'));if(p.indexing)for(const t of String(p.indexing).split(',').filter(Boolean))tags.append(el('span',t.trim(),'tag'));if(p.impact)tags.append(el('span',p.impact,'tag'));if(isTETCI(p))for(const t of ['SCIE','Scopus / SJR Q1 (2025)','JCR Q2 (2025)','JIF 6.0 (2025)'])tags.append(el('span',t,'tag'));if(p.status&&p.status!=='Published')tags.append(el('span',p.status,'tag'));a.append(tags,el('h3',p.title));if(p.authors)a.append(el('p',p.authors));if(p.venue)a.append(el('p',p.venue,'muted'));const actions=el('div','','pubactions');if(p.doi&&/^10\.\d{4,9}\//i.test(doiKey(p.doi)))actions.append(link('DOI ↗','https://doi.org/'+doiKey(p.doi)));if(p.code)actions.append(link('ORCID record ↗','https://orcid.org/0000-0002-2860-2754/work/'+encodeURIComponent(p.code)));const b=el('button','Copy citation');b.type='button';b.onclick=async()=>{const citation=[p.authors,p.year?`(${p.year}).`:'',p.title+'.',p.venue,p.doi].filter(Boolean).join(' ');try{await navigator.clipboard.writeText(citation);b.textContent='Copied';setTimeout(()=>b.textContent='Copy citation',1800)}catch{window.prompt('Copy citation:',citation)}};actions.append(b);a.append(actions);$('publist').append(a)}
 if(!list.length)$('publist').append(el('p','No publications match these filters.'));
}

if ($('publist')) {
 const type=$('type'); for(const t of new Set(publications.map(p=>p.type)))if(![...type.options].some(o=>o.value===t))type.append(el('option',t));
 for(const id of ['search','type','year','index'])$(id).addEventListener('input',render);
 render(); if($('orcidstatus'))$('orcidstatus').hidden=true;
}
function statusText(){const s=SITE_DATA.status;return s.state==='ok'?'ORCID last synchronized: '+new Date(s.last_success).toLocaleString():s.last_success?'Showing cached records · Last successful ORCID sync: '+new Date(s.last_success).toLocaleString():'Showing curated records · ORCID synchronization not yet completed.'}
function dateLabel(d){if(!d)return 'Date not specified';if(d.length===4)return d;if(d.length===7)return new Date(d+'-01T00:00:00Z').toLocaleDateString('en-GB',{month:'short',year:'numeric',timeZone:'UTC'});return new Date(d+'T00:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});}
function eventLabel(e){return e.end_date&&e.end_date!==e.date?dateLabel(e.date)+' – '+dateLabel(e.end_date):dateLabel(e.date);}
function certificatePath(e){const p=String(e.certificate||'');return /^assets\/certificates\/presentations\/[a-z0-9-]+\.webp$/.test(p)?p:'';}
function certificateLink(e,preview=false){const p=certificatePath(e);if(!p)return null;const wrap=el('div','','certificate-record');if(e.certificate_type)wrap.append(el('p',e.certificate_type,'certificate-type'));if(preview){const details=el('details');details.append(el('summary','View certificate preview'));const a=link('',p);a.target='_blank';a.rel='noopener';const img=el('img');img.src=p;img.alt='Presentation certificate for '+e.title;img.loading='lazy';img.decoding='async';a.append(img);details.append(a);wrap.append(details);}const a=link('Open original certificate ↗',p);a.target='_blank';a.rel='noopener';wrap.append(a);return wrap;}
// Sort by actual event date, never by discovery/import date. Unknown dates last.
const eventDate=e=>/^\d{4}(?:-\d{2}(?:-\d{2})?)?$/.test(String(e.date||''))?String(e.date):'';
const compareEvents=(a,b)=>Number(!!b.pinned)-Number(!!a.pinned)||eventDate(b).localeCompare(eventDate(a));
function isRecentEvent(e){const d=eventDate(e);if(d.length!==10)return false;const days=(Date.now()-Date.parse(d+'T00:00:00Z'))/86400000;return days>=0&&days<30;}
function newsRender(target,items){target.replaceChildren();for(const e of items){const a=el('article','','news-item');a.append(el('div',eventLabel(e),'news-date'));const body=el('div');body.append(el('div',e.category,'news-meta'));const h=el('h3');h.append(link(e.title,/^[a-z]+\.html$/.test(e.url||'')?e.url:'news.html'));body.append(h);if(e.description)body.append(el('p',e.description));const cert=certificateLink(e);if(cert)body.append(cert);if(isRecentEvent(e))body.append(el('small','Recent event','new-label'));if(e.pinned)body.append(el('small','Pinned announcement'));a.append(body);target.append(a);}if(!items.length)target.append(el('p','No matching updates.'));}
if($('syncStatus'))$('syncStatus').hidden=true;
if($('publicationCount'))$('publicationCount').textContent=publications.filter(p=>(p.status||'Published')==='Published').length;
if($('copyrightCount'))$('copyrightCount').textContent=SITE_DATA.copyrights.length;
if($('recent'))newsRender($('recent'),[...SITE_DATA.updates].sort(compareEvents).slice(0,6));
if($('newsList')){const c=$('newsCategory');[...new Set(SITE_DATA.updates.map(e=>e.category))].sort().forEach(v=>c.append(el('option',v)));const refresh=()=>newsRender($('newsList'),SITE_DATA.updates.filter(e=>(c.value==='All'||e.category===c.value)&&norm([e.title,e.description,e.date].join(' ')).includes(norm($('newsSearch').value))).sort(compareEvents));c.addEventListener('change',refresh);$('newsSearch').addEventListener('input',refresh);refresh();}
if($('iplist')){$('iplist').replaceChildren();for(const c of [...SITE_DATA.copyrights].sort((a,b)=>b.date.localeCompare(a.date))){const a=el('article','','ip-record');a.append(el('small',c.registration+' · '+dateLabel(c.date)),el('h3',c.title),el('p',c.contributors));$('iplist').append(a)}}
if($('activitylist')){$('activitylist').replaceChildren();for(const e of [...SITE_DATA.events].sort(compareEvents)){const a=el('article');a.append(el('small',eventLabel(e)+' · '+e.category),el('h3',e.title),el('p',e.description));const cert=certificateLink(e,true);if(cert)a.append(cert);$('activitylist').append(a)}}
if($('menuToggle'))$('menuToggle').addEventListener('click',()=>{const b=$('menuToggle'),open=b.getAttribute('aria-expanded')!=='true';b.setAttribute('aria-expanded',String(open));document.querySelector('nav').classList.toggle('open',open)});

for(const d of document.querySelectorAll(".nav-group"))d.addEventListener("toggle",()=>{if(d.open)for(const other of document.querySelectorAll(".nav-group"))if(other!==d)other.open=false;});
