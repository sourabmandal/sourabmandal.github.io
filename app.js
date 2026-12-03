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
 const list=publications.filter(p=>(type==='All'||p.type===type)&&(year==='All'||String(p.year)===year)&&(index==='All'||isTETCI(p))&&norm([p.title,p.authors,p.doi,p.venue].join(' ')).includes(q)).sort((a,b)=>(b.year||0)-(a.year||0));
 $('pubcount').textContent=publications.length;$('publist').replaceChildren();
 for(const p of list){const a=el('article'),tags=el('div');tags.append(el('span',p.type,'tag'),el('span',String(p.year||'Year unavailable'),'tag'));if(isTETCI(p))for(const t of ['SCIE','Scopus / SJR Q1 (2025)','JCR Q2 (2025)','JIF 6.0 (2025)'])tags.append(el('span',t,'tag'));a.append(tags,el('h3',p.title));if(p.authors)a.append(el('p',p.authors));if(p.venue)a.append(el('p',p.venue,'muted'));const actions=el('div','','pubactions');if(p.doi&&/^10\.\d{4,9}\//i.test(doiKey(p.doi)))actions.append(link('DOI ↗','https://doi.org/'+doiKey(p.doi)));if(p.code)actions.append(link('ORCID record ↗','https://orcid.org/0000-0002-2860-2754/work/'+encodeURIComponent(p.code)));const b=el('button','Copy citation');b.type='button';b.onclick=async()=>{const citation=[p.authors,p.year?`(${p.year}).`:'',p.title+'.',p.venue,p.doi].filter(Boolean).join(' ');try{await navigator.clipboard.writeText(citation);b.textContent='Copied';setTimeout(()=>b.textContent='Copy citation',1800)}catch{window.prompt('Copy citation:',citation)}};actions.append(b);a.append(actions);$('publist').append(a)}
 if(!list.length)$('publist').append(el('p','No publications match these filters.'));
}
for(const id of ['search','type','year','index'])$(id).addEventListener('input',render);
for(const [title,number,date,authors] of SITE_DATA.copyrights){const a=el('article');a.append(el('span','Registered copyright','tag'),el('h3',title),el('p',authors),el('strong',number),el('p',date,'muted'));$('iplist').append(a)}
for(const [title,description] of SITE_DATA.activities){const a=el('article');a.append(el('h3',title),el('p',description));$('activitylist').append(a)}
try{document.body.classList.toggle('dark',localStorage.getItem('sm-theme')==='dark')}catch{}
$('theme').onclick=()=>{document.body.classList.toggle('dark');try{localStorage.setItem('sm-theme',document.body.classList.contains('dark')?'dark':'light')}catch{}};
$('print').onclick=()=>window.print();render();
async function syncORCID(){try{const r=await fetch('https://pub.orcid.org/v3.0/0000-0002-2860-2754/works',{headers:{Accept:'application/json'},signal:AbortSignal.timeout(12000)});if(!r.ok)throw Error('ORCID unavailable');const data=await r.json();if(!Array.isArray(data.group))throw Error('Invalid ORCID response');for(const g of data.group){const w=g['work-summary']?.[0];if(!w)continue;const title=w.title?.title?.value;if(!title)continue;const doi=(w['external-ids']?.['external-id']||[]).find(x=>x['external-id-type']==='doi')?.['external-id-value'];const existing=publications.find(p=>(doi&&doiKey(p.doi)===doiKey(doi))||norm(p.title)===norm(title));if(existing){existing.code=w['put-code'];continue}const type=w.type==='journal-article'?'Journal':w.type?.startsWith('conference')?'Conference':'Other';// Only published-looking record types, not submitted manuscripts or preprints.
if(!['journal-article','conference-paper','conference-abstract','book','book-chapter','edited-book'].includes(w.type))continue;
publications.push({title,year:Number(w['publication-date']?.year?.value)||null,venue:w['journal-title']?.value||'',doi:doi?'https://doi.org/'+doiKey(doi):'',type,code:w['put-code']})} $('orcidstatus').textContent='Curated records supplemented by public ORCID records (self-reported).';render()}catch{$('orcidstatus').textContent='Showing curated records. Live ORCID is currently unavailable.'}}
syncORCID();
