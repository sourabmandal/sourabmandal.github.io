import unittest,tempfile,pathlib,json,copy
from unittest.mock import patch
import sync_orcid as s
class SyncTests(unittest.TestCase):
 def test_dedup(self):
  p={'title':'Same paper','doi':'10.1234/a','authors':'Verified','year':2024,'type':'Journal'}
  remote=[dict(p,doi='https://doi.org/10.1234/A',authors='Wrong',source='ORCID'),dict(p,doi='10.1234/b',source='Crossref')]
  m=s.merge([p],remote); self.assertEqual(len(m),2); self.assertEqual(m[0]['authors'],'Verified'); self.assertEqual(m[0]['sources'],['Manual','ORCID'])
 def test_offline_news_and_cache(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=pathlib.Path(tmp); (root/'data').mkdir(); d=root/'data'; old={'title':'Old','year':2023,'type':'Journal','doi':'10.1234/old'}; new={'title':'New','year':2024,'type':'Conference','doi':'10.1234/new','status':'Published'}; cp={'registration':'L-1','title':'Existing copyright','date':'2024-01-01'}; ev={'id':'event1','title':'Existing event','category':'Academic','date':'2024','url':'news.html'}
   for name,v in [('publications.json',[old]),('copyrights.json',[cp]),('events.json',[ev]),('snapshot.json',{'publications':[old],'copyrights':[cp],'events':[ev],'caches':{'ORCID':[old]}}),('manual.json',{'publications':[new],'copyrights':[],'events':[dict(ev,id='event2',title='New event')],'hidden':[]})]: (d/name).write_text(json.dumps(v))
   with patch.object(s,'ROOT',root),patch.object(s,'D',d):
    s.build(True); snap=json.loads((d/'snapshot.json').read_text()); self.assertEqual(len(snap['publications']),2); self.assertIn('doi:10.1234/new',snap['detected']); self.assertIn('event2',snap['detected']); self.assertEqual(next(x for x in snap['updates'] if x['title']=='New')['date'],'2024'); self.assertEqual(len(snap['updates']),5)
    with patch.object(s,'orcid',side_effect=RuntimeError),patch.object(s,'crossref',side_effect=RuntimeError),patch.object(s,'openalex',side_effect=RuntimeError): s.build(False)
    again=json.loads((d/'snapshot.json').read_text()); self.assertEqual(len(again['publications']),2); self.assertEqual(again['sources_status']['ORCID']['state'],'cached')
if __name__=='__main__': unittest.main()
