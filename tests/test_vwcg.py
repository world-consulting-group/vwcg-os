import sys,copy,json,unittest;sys.path.insert(0,'vwcg-os');import vwcg as v
def ans(over=None,mods=('M01',),default=3,**k):
    a={"company":"T","scores":{m:{d['name']:{"score":default,"evidence":"x","outside_evidence":True,"outside_evidence_date":__import__("datetime").date.today().isoformat()} for d in v.dims(m)} for m in mods}}
    for (m,d),s in (over or {}).items(): a["scores"][m][d]["score"]=s
    a.update(k);return a
A=[d['name'] for d in v.dims('M01') if d['block']==v.AERI]
def ae(x,**k): return ans({('M01',d):x for d in A},**k)
class T(unittest.TestCase):
    def test_edges(self): self.assertEqual([v.rawband(x,2,3.5) for x in(0,1.5,2,3.5,4)],['red','amber'][:1]*2+['amber']*2+['green'])
    def test_aeri(self):
        for s,b in((1.5,'red'),(2,'amber'),(3.5,'amber'),(4,'green')): self.assertEqual(v.compute(ae(s))['aeri']['band'],b)
    def test_weights(self): self.assertEqual(v.compute(ans(default=5))['composite']['M01'],5)
    def test_all13(self):
        r=v.compute(ans(mods=tuple(v.MODS),default=0)); self.assertEqual(len(r['cells']),76)
        run,w=v.queue(r); c={}
        for e in run:
            if not e['safety']: c[e['owner']]=c.get(e['owner'],0)+1
        self.assertLessEqual(max(c.values()),3); self.assertTrue(w); v.report(r)
    def test_every_red_fires(self):
        for m in v.MODS:
            for d in v.dims(m):
                r=v.compute(ans({(m,d['name']):0},mods=('M01',m) if m!='M01' else ('M01',)))
                self.assertTrue([f for f in r['fired'] if f['signal']==d['name']],(m,d['name']))
    def test_evidence_cap(self):
        a=ans(default=5); a['scores']['M01']['Change Advocacy']['outside_evidence']=False
        self.assertEqual(v.compute(a)['cells']['M01|Change Advocacy']['band'],'amber')
    def test_evidence_cap_drops_previous_green(self):
        p=v.compute(ans(default=4)); a=ans(default=4); a['scores']['M01']['Change Advocacy']['outside_evidence']=False
        self.assertEqual(v.compute(a,p)['cells']['M01|Change Advocacy']['band'],'amber')
    def test_loosen_needs_rescore(self):
        p=v.compute(ae(1.5)); self.assertEqual(v.compute(ae(4),p)['aeri']['band'],'red'); self.assertEqual(v.compute(ae(4,independent_rescore=True,rescored_by="Kim"),p)['aeri']['band'],'green')
    def test_tighten_first_reading(self): self.assertEqual(v.compute(ae(1.5),v.compute(ae(4)))['aeri']['band'],'red')
    def test_safety_dim_tightens_and_holds(self):
        k=('M01','Data Hygiene'); p=v.compute(ans({k:1.5}))
        n=v.compute(ans({k:3}),p); self.assertTrue([f for f in n['fired'] if f['signal']=='Data Hygiene' and f['kind']=='safety'])
        n=v.compute(ans({k:3},independent_rescore=True,rescored_by="Kim"),p); self.assertFalse([f for f in n['fired'] if f['signal']=='Data Hygiene' and f['kind']=='safety'])
    def test_margin(self):
        k=('M02','SOP Coverage'); p=v.compute(ans({k:1.5},mods=('M01','M02'))); n=v.compute(ans({k:2},mods=('M01','M02')),p)
        self.assertEqual(n['cells']['M02|SOP Coverage']['band'],'red'); self.assertEqual(v.compute(ans({k:2},mods=('M01','M02')),n)['cells']['M02|SOP Coverage']['band'],'amber')
    def test_measured(self):
        for x,b in((14.9,0),(15,3)): self.assertEqual(len([f for f in v.compute(ans(measured={"revenue_share_largest_client_pct":x}))['fired'] if 'Largest' in f['signal']]),b)
    def test_bad(self):
        for a in (ans({('M01','Data Hygiene'):6}),ans({('M01','Data Hygiene'):2.3}),ans(mods=('M03',),default=2.5),ans(measured={"x":1}),ans(events=["nope"]),{"company":"T","scores":{"M01":{"Data Hygiene":2}}}):
            with self.assertRaises(v.Err): v.compute(a)
    def test_every_event(self):
        for e in v.event_names(): self.assertTrue([f for f in v.compute(ans(events=[e]))['fired'] if f['signal']==e],e)
    def test_ai(self):
        u={"name":"n","connects_to_company_systems":False,"runs_on_schedule":False,"person_reviews_every_output":True,"personal_or_regulated_data":False,"restricted_data":False}
        L,S,F=[v.compute(ae(x)) for x in(1,3,4.5)]; g=dict(roi=4,data_readiness=4,data_sensitivity=1,error_tolerance=2,effort=2); dep=dict(u,connects_to_company_systems=True,grid=g)
        self.assertIn('YES, on a company',v.ai_check(u,L)); self.assertIn('WAIT',v.ai_check(dep,L)); self.assertIn('SANDBOX',v.ai_check(dep,S)); self.assertIn('NOT IN THIS',v.ai_check(dict(dep,grid=dict(g,error_tolerance=4)),S))
        self.assertIn('PAUSE',v.ai_check(dict(u,restricted_data=True),F)); self.assertIn('Grid rank: 21',v.ai_check(dep,F)); self.assertIn('WAIT',v.ai_check(dict(u,person_reviews_every_output=False),L))
unittest.main()
