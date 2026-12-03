"""Build public site data; Python standard library only."""
import json, pathlib, datetime, re, urllib.request, argparse, html, xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parents[1]
D=ROOT/'data'; ORCID='0000-0002-2860-2754'; BASE='https://sourabmandal.github.io/'
def read(name,default=None):
 p=D/name
 return json.loads(p.read_text()) if p.exists() else default
def write(name,obj):
 (D/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def norm(s): return re.sub(r'[^a-z0-9]+',' ',str(s or '').lower()).strip()
def doi(s): return re.sub(r'^https?://(?:dx\.)?doi\.org/','',str(s or '').strip(),flags=re.I).lower()
def key(p): return 'doi:'+doi(p['doi']) if p.get('doi') else 'orcid:'+str(p['code']) if p.get('code') else 'title:'+norm(p['title'])
def date_of(w):
 d=w.get('publication-date') or {}; parts=[]
 for k in ('year','month','day'):
  v=(d.get(k) or {}).get('value')
  if not v: break
  parts.append(str(v).zfill(4 if k=='year' else 2))
 return '-'.join(parts)
def parse(payload):
 if not isinstance(payload.get('group'),list): raise ValueError('Invalid ORCID response')
 out=[]
 for g in payload['group']:
  works=g.get('work-summary') or []
  works=sorted(works,key=lambda w:int(w.get('display-index') or 0),reverse=True)
  w=next((w for w in works if w.get('type') in ('journal-article','conference-paper','conference-abstract','book','book-chapter','edited-book','report','preprint','data-set','software')),None)
  if not w: continue
  title=((w.get('title') or {}).get('title') or {}).get('value')
  if not title: continue
  ids=(w.get('external-ids') or {}).get('external-id') or []
  d=next((doi(i.get('external-id-value')) for i in ids if i.get('external-id-type')=='doi' and i.get('external-id-relationship') in (None,'self')), '')
  dt=date_of(w); t=w['type']; typ='Journal' if t=='journal-article' else 'Conference' if t.startswith('conference') else 'Preprint' if t=='preprint' else 'Other'
  out.append(dict(title=title,year=int(dt[:4]) if dt else None,date=dt,venue=(w.get('journal-title') or {}).get('value') or '',doi=d,type=typ,code=w.get('put-code'),source='ORCID'))
 return out

def merge(curated,remote):
 result=[dict(p,source='Curated') for p in curated]
 for p in remote:
  match=next((x for x in result if (p.get('doi') and doi(x.get('doi'))==doi(p['doi'])) or (p.get('code') and x.get('code')==p['code']) or (norm(x['title'])==norm(p['title']) and not (x.get('doi') and p.get('doi') and doi(x['doi'])!=doi(p['doi'])))),None)
  if match:
   for k,v in p.items():
    if v not in (None,''): match[k]=v
   match['source']='Curated + ORCID'
  else: result.append(p.copy())
 return sorted(result,key=lambda p:p.get('date') or str(p.get('year') or ''),reverse=True)
def build(offline=False):
 now=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'); today=now[:10]
 old=read('snapshot.json',{}); remote=old.get('remote',[]); status=old.get('status',{'state':'not-synced','last_success':None}); checked=False
 if not offline:
  try:
   req=urllib.request.Request(f'https://pub.orcid.org/v3.0/{ORCID}/works',headers={'Accept':'application/json','User-Agent':'SourabMandalWebsite/4.0'})
   with urllib.request.urlopen(req,timeout=25) as r: remote=parse(json.load(r))
   status={'state':'ok','last_success':now}; checked=True
  except Exception as e:
   status={**status,'state':'cached'}; print('ORCID unavailable; retaining saved records:',e)
 pubs=merge(read('publications.json',[]),remote); copyrights=read('copyrights.json',[]); events=read('events.json',[])
 previous=old.get('publications',[]); detected=old.get('detected',{}); changes=old.get('changes',[])
 if checked and old.get('status',{}).get('last_success'):
  for p in pubs:
   prior=next((x for x in previous if key(x)==key(p) or (p.get('code') and p['code']==x.get('code')) or norm(x['title'])==norm(p['title'])),None)
   if prior is None: detected[key(p)]=today
   elif (doi(p.get('doi'))!=doi(prior.get('doi')) or p.get('year')!=prior.get('year') or p.get('type')!=prior.get('type')):
    changes.append({'id':key(p)+':'+today,'title':'Publication details updated: '+p['title'],'date':today,'category':'Publication update','url':'publications.html','source':'ORCID'})
 updates=[]
 for p in pubs:
  dt=p.get('date') or str(p.get('year') or ''); k=key(p)
  updates.append({'id':k,'title':p['title'],'date':dt,'detected':detected.get(k),'category':'Preprint' if p['type']=='Preprint' else 'Publication' if p['type'] in ('Journal','Conference') else 'Research output','description':p.get('venue',''),'url':'publications.html','source':p.get('source','Curated')})
 for c in copyrights: updates.append({'id':c['registration'],'title':c['title'],'date':c['date'],'category':'Copyright','description':c['registration'],'url':'copyrights.html','source':'Website records'})
 for e in events: updates.append({**e,'source':'Website records'})
 updates+=changes[-100:]; updates.sort(key=lambda e:(e.get('pinned',False),e.get('date') or ''),reverse=True)
 snapshot={'publications':pubs,'copyrights':copyrights,'events':events,'updates':updates,'status':status,'remote':remote,'detected':detected,'changes':changes[-100:]}
 write('snapshot.json',snapshot)
 # JavaScript fallback works even when opened directly from disk.
 (ROOT/'data.js').write_text('const SITE_DATA = '+json.dumps(snapshot,ensure_ascii=False,indent=2)+';\n')
 rss=ET.Element('rss',version='2.0'); channel=ET.SubElement(rss,'channel');
 for k,v in [('title','Sourab Mandal — News & Events'),('link',BASE),('description','Research and professional updates')]: ET.SubElement(channel,k).text=v
 for e in updates:
  item=ET.SubElement(channel,'item'); ET.SubElement(item,'title').text=e['title']; ET.SubElement(item,'link').text=BASE+e['url']; ET.SubElement(item,'guid',isPermaLink='false').text=e['id']; ET.SubElement(item,'description').text=(e.get('date') or 'Date not specified')+' · '+e['category']+' · '+e.get('description','')
 ET.ElementTree(rss).write(ROOT/'feed.xml',encoding='utf-8',xml_declaration=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser(); ap.add_argument('--offline',action='store_true'); build(ap.parse_args().offline)
