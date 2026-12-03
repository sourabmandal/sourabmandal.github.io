"""Build public data from curated records and identity-bound scholarly APIs."""
import json,pathlib,datetime,re,urllib.request,urllib.parse,os,argparse,xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parents[1]; D=ROOT/'data'; ORCID='0000-0002-2860-2754'; BASE='https://sourabmandal.github.io/'
def read(n,d):
 p=D/n; return json.loads(p.read_text()) if p.exists() else d
def write(n,v): (D/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def norm(s): return re.sub(r'[^\w]+',' ',str(s or '').casefold()).strip()
def doi(s): return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',str(s or '').strip(),flags=re.I).lower()
def key(p): return 'doi:'+doi(p['doi']) if p.get('doi') else 'title:'+norm(p['title'])
def same(a,b):
 x,y=doi(a.get('doi')),doi(b.get('doi'))
 return x==y if x and y else bool(a.get('code') and a.get('code')==b.get('code')) or norm(a['title'])==norm(b['title'])
def get(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'Accept':'application/json','User-Agent':'SourabMandalAcademicWebsite/6 (https://sourabmandal.github.io/)'}),timeout=25) as r: return json.load(r)
def query(url,params): return get(url+'?'+urllib.parse.urlencode(params))
def typ(t): return {'journal-article':'Journal','article':'Journal','conference-paper':'Conference','proceedings-article':'Conference','book':'Book','book-chapter':'Book chapter','preprint':'Preprint','posted-content':'Preprint','dataset':'Dataset','data-set':'Dataset','report':'Report','software':'Software'}.get(t,'Other')
def orcid():
 out=[]
 for g in get(f'https://pub.orcid.org/v3.0/{ORCID}/works')['group']:
  for w in sorted(g.get('work-summary',[]),key=lambda w:int(w.get('display-index') or 0),reverse=True):
   title=((w.get('title') or {}).get('title') or {}).get('value'); t=typ(w.get('type'))
   if not title or t=='Other': continue
   ids=(w.get('external-ids') or {}).get('external-id') or []; d=next((doi(i.get('external-id-value')) for i in ids if i.get('external-id-type')=='doi' and i.get('external-id-relationship') in (None,'self')),'')
   parts=[]
   for k in ['year','month','day']:
    v=((w.get('publication-date') or {}).get(k) or {}).get('value')
    if not v: break
    parts.append(str(v).zfill(4 if k=='year' else 2))
   dt='-'.join(parts); out.append(dict(title=title,doi=d,type=t,year=int(parts[0]) if parts else None,date=dt,venue=(w.get('journal-title') or {}).get('value') or '',code=w.get('put-code'),source='ORCID')); break
 return out
def crossref():
 out=[]; cursor='*'
 for _ in range(20):
  m=query('https://api.crossref.org/works',{'filter':'orcid:'+ORCID,'rows':100,'cursor':cursor})['message']; items=m['items']
  for w in items:
   if not any(str(a.get('ORCID','')).rstrip('/').endswith('/'+ORCID) or a.get('ORCID')==ORCID for a in w.get('author',[])): continue
   title=next(iter(w.get('title',[])),''); parts=(w.get('published') or {}).get('date-parts',[[]])[0]; dt='-'.join(str(x).zfill(4 if i==0 else 2) for i,x in enumerate(parts))
   if title: out.append(dict(title=title,doi=doi(w.get('DOI')),type=typ(w.get('type')),year=parts[0] if parts else None,date=dt,authors=', '.join(' '.join(filter(None,[a.get('given'),a.get('family')])) for a in w.get('author',[])),venue=next(iter(w.get('container-title',[])),''),source='Crossref'))
  if len(items)<100: return out
  cursor=m['next-cursor']
 raise RuntimeError('Crossref pagination limit reached; retaining cache')
def openalex():
 k=os.getenv('OPENALEX_API_KEY'); out=[]; cursor='*'
 if not k: raise RuntimeError('OpenAlex key not configured')
 for _ in range(20):
  m=query('https://api.openalex.org/works',{'filter':'authorships.author.orcid:'+ORCID,'api_key':k,'per_page':100,'cursor':cursor})
  for w in m['results']:
   if not w.get('title'): continue
   out.append(dict(title=w['title'],doi=doi(w.get('doi')),type=typ(w.get('type')),year=w.get('publication_year'),date=w.get('publication_date') or '',authors=', '.join(a['author'].get('display_name','') for a in w.get('authorships',[])),venue=((w.get('primary_location') or {}).get('source') or {}).get('display_name',''),citations=w.get('cited_by_count'),source='OpenAlex'))
  cursor=m.get('meta',{}).get('next_cursor')
  if not cursor or len(m['results'])<100: return out
 raise RuntimeError('OpenAlex pagination limit reached; retaining cache')
def merge(curated,remote):
 out=[]
 for p in [*curated,*remote]:
  if not p.get('title'): continue
  hit=next((x for x in out if same(x,p)),None)
  if hit is None: out.append(dict(p,sources=[p.get('source','Manual')]))
  else:
   for k,v in p.items():
    if k not in ('source','sources') and hit.get(k) in (None,'',[]) and v not in (None,'',[]): hit[k]=v
   hit['sources']=list(dict.fromkeys(hit['sources']+[p.get('source','Manual')]))
 return sorted(out,key=lambda p:p.get('date') or str(p.get('year') or ''),reverse=True)
def event_date(e):
 d=str(e.get('date') or '')
 return d if re.fullmatch(r'\d{4}(?:-\d{2}(?:-\d{2})?)?',d) else ''
def event_order(e):
 return (bool(e.get('pinned')),event_date(e))
def build(offline=False):
 today=datetime.datetime.now(datetime.timezone.utc).date().isoformat(); old=read('snapshot.json',{}); manual=read('manual.json',{'publications':[],'copyrights':[],'events':[],'hidden':[]}); caches=old.get('caches',{'ORCID':old.get('remote',[])}); status=old.get('sources_status',{}); 
 for name,fn in [('ORCID',orcid),('Crossref',crossref),('OpenAlex',openalex)]:
  if offline: continue
  try: caches[name]=fn(); status[name]={'state':'ok','last_success':today}
  except Exception as exc: status[name]={**status.get(name,{}),'state':'cached' if name in caches else 'unavailable'}; print(name,'unavailable:',type(exc).__name__) # never print secret-bearing URLs
 # Manual records precede original curated records; no remote overwrite of confirmed fields.
 pubs=merge([dict(p,source='Manual') for p in manual.get('publications',[])]+[dict(p,source='Curated') for p in read('publications.json',[])],[p for rows in caches.values() for p in rows]); hidden=set(manual.get('hidden',[])); pubs=[p for p in pubs if key(p) not in hidden and p.get('status','Published') in ('Published','Accepted','In press','Preprint')]
 def combine(a,b,k): return list({x[k]:x for x in a+b}.values())
 copyrights=combine(read('copyrights.json',[]),manual.get('copyrights',[]),'registration'); events=combine(read('events.json',[]),manual.get('events',[]),'id'); detected=old.get('detected',{}); updates=[]
 for p in pubs:
  prior=next((x for x in old.get('publications',[]) if same(x,p)),None); k=key(p)
  if prior is None and old.get('publications'): detected[k]=today
  if prior and prior.get('status','Published')!=p.get('status','Published'): detected[k]=today
  if p.get('announce',True): updates.append(dict(id=k,title=p['title'],date=p.get('date') or str(p.get('year') or ''),detected=detected.get(k),category='Publication' if p.get('status','Published')=='Published' else p['status'],description=p.get('venue',''),url='publications.html',pinned=p.get('featured',False)))
 for c in copyrights:
  k=c['registration'];
  if old.get('copyrights') and not any(x['registration']==k for x in old['copyrights']): detected[k]=today
  if c.get('announce',True): updates.append(dict(id=k,title=c['title'],date=c['date'],detected=detected.get(k),category='Copyright',description=k,url='copyrights.html'))
 for e in events:
  if old.get('events') and not any(x['id']==e['id'] for x in old['events']): detected[e['id']]=today
  updates.append({**e,'detected':detected.get(e['id'])})
 updates=[e for e in updates if e['id'] not in hidden]; updates.sort(key=event_order,reverse=True)
 snap=dict(publications=pubs,copyrights=copyrights,events=events,updates=updates,caches=caches,sources_status=status,detected=detected,status=status.get('ORCID',{'state':'not-synced','last_success':None}))
 write('snapshot.json',snap); (ROOT/'data.js').write_text('const SITE_DATA = '+json.dumps(snap,ensure_ascii=False,indent=2)+';\n')
 rss=ET.Element('rss',version='2.0'); channel=ET.SubElement(rss,'channel')
 for k,v in [('title','Sourab Mandal — News & Events'),('link',BASE),('description','Research and professional updates')]: ET.SubElement(channel,k).text=v
 for e in sorted(updates,key=event_date,reverse=True):
  item=ET.SubElement(channel,'item'); ET.SubElement(item,'title').text=e['title']; ET.SubElement(item,'link').text=urllib.parse.urljoin(BASE,e['url']); ET.SubElement(item,'guid',isPermaLink='false').text=e['id']; ET.SubElement(item,'description').text=(e.get('date') or 'Date not specified')+' · '+e['category']+' · '+e.get('description','')
 ET.ElementTree(rss).write(ROOT/'feed.xml',encoding='utf-8',xml_declaration=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser(); ap.add_argument('--offline',action='store_true'); build(ap.parse_args().offline)
