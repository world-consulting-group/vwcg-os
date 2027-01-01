"""Tests for the ruling on late and undated deals (version 1.4). The expected days are typed here from the two benchmark files, not read from the tool."""
import csv,datetime as dt,json,os,shutil,subprocess,sys,tempfile,unittest
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V=os.path.join(ROOT,'vwcg-os','vwcg.py'); D=dt.date(2026,12,29)
OUT,ASK,NONE='Take it out of the forecast until the buyer names a new closing date','Ask the buyer for a closing date','No judgment'
ago=lambda n,day=D: (day-dt.timedelta(days=n)).isoformat()
H=['Deal','Amount','Stage','Created','Close Date','Next step']
class J(unittest.TestCase):
    def setUp(s): s.d=tempfile.mkdtemp(); s.addCleanup(shutil.rmtree,s.d,True)
    def sh(s,rows,*a,head=H,day=D):
        p=os.path.join(s.d,'d.csv')
        with open(p,'w',newline='',encoding='utf-8') as h: csv.writer(h).writerows([head]+rows)
        q=subprocess.run([sys.executable,V,'run','M06',p,*a,'--today',day.isoformat()],cwd=s.d,capture_output=True,text=True,encoding='utf-8'); s.assertNotIn('Traceback',q.stderr); return q.returncode,q.stdout,q.stderr
    def go(s,*a,**k): c,o,e=s.sh(*a,**k); s.assertEqual(c,0,e); return o
    def rul(s,rows,*a,**k):
        o=s.go(rows,*a,**k); s.o=o; 
        with open(os.path.join(s.d,'vwcg-os-data','results','M06.json'),encoding='utf-8') as h: r=json.load(h)
        t=[x for x in r['tables'] if x['title'].startswith('What to do with')]
        return {x[1]:x[3] for x in t[0]['rows']} if t else {}
    def one(s,n,amt,*a,**k): return s.rul([['A',amt,'Proposal',ago(n),'','x']],*a,**k).get('A')
    def at(s,amt,ask,out,*a):
        """Quiet on the asking day, ask one day later, still ask on the last day, out one day later."""
        s.assertIsNone(s.one(ask,amt,*a),(amt,ask)); s.assertEqual(s.one(ask+1,amt,*a),ASK,(amt,ask))
        if out: s.assertEqual(s.one(out,amt,*a),ASK,(amt,out)); s.assertEqual(s.one(out+1,amt,*a),OUT,(amt,out))
        else: s.assertEqual(s.one(3000,amt,*a),ASK)
    def test_software_by_size(s):
        for amt,ask,out in ((9999,35,50),(10000,70,100),(49999,70,100),(50000,150,190),(499999,150,190),(500000,180,None),(900000,180,None)): s.at(amt,ask,out,'--sells','software')
    def test_services(s):
        for amt in (900,80000,2000000,''): s.at(amt,120,180,'--sells','services')
    def test_quotes_are_never_taken_out(s):
        s.at(900,7,None,'--sells','quotes'); s.assertIn('second one',s.o); s.one(30,900,'--sells','quotes'); s.assertNotIn('second one',s.o)
        r=[['A','900','Proposal',ago(400),ago(300),'x']]; s.rul(r,'--sells','quotes',day=D-dt.timedelta(days=60)); s.assertEqual(s.rul(r,'--sells','quotes')['A'],ASK)
    def test_late_deals(s):
        f=lambda n,day=D: s.rul([['A','900','Proposal',ago(200),ago(n),'x']],day=day).get('A')
        s.assertIsNone(f(0)); s.assertIsNone(f(-5)); s.assertEqual(f(1),ASK); s.assertEqual(f(90),ASK)
        s.assertEqual(f(91),ASK); s.assertIn('leaves the forecast on '+(D+dt.timedelta(days=14)).isoformat(),s.o)
    def test_grace_counts_from_the_first_time_it_was_named(s):
        r=[['A','900','Proposal',ago(300),ago(120),'x']]
        s.assertEqual(s.rul(r,day=D-dt.timedelta(days=13))['A'],ASK); s.assertEqual(s.rul(r)['A'],ASK); s.assertEqual(s.rul(r,day=D+dt.timedelta(days=1))['A'],OUT)
        r[0][4]=ago(-40); s.assertEqual(s.rul(r,day=D+dt.timedelta(days=2)),{})                 # a new date brings it back
        r[0][4]=ago(100); s.assertEqual(s.rul(r,day=D+dt.timedelta(days=3))['A'],ASK)           # another past date starts the days again
    def test_seen_late_but_not_90_days_late(s):
        r=[['A','900','Proposal',ago(300),ago(90),'x']]; s.rul(r,day=D-dt.timedelta(days=60)); s.assertEqual(s.rul(r)['A'],ASK); s.assertEqual(s.rul(r,day=D+dt.timedelta(days=1))['A'],OUT)
    def won(s,n,amt,days=(10,20,30,40)): return [['W%d'%i,amt,'Closed Won',ago(300),ago(300-days[i%len(days)]),''] for i in range(n)]
    def test_own_deals_come_first(s):
        # 12 wins of 10, 20, 30 and 40 days: three quarters by day 32.5, twice the average is 50
        w=s.won(12,'900'); f=lambda n,*a: s.rul(w+[['A','800','Proposal',ago(n),'','x']],*a).get('A')
        for a in ((),('--sells','software'),('--sells','services'),('--sells','other')): s.assertIsNone(f(32,*a)); s.assertEqual(f(33,*a),ASK); s.assertEqual(f(50,*a),ASK); s.assertEqual(f(51,*a),OUT)
        s.assertNotIn('Revspire',s.o)
    def test_nine_own_deals_are_not_enough(s):
        for n,x in ((9,NONE),(10,OUT)): s.assertEqual(s.rul(s.won(n,'900')+[['A','800','Proposal',ago(60),'','x']])['A'],x)
    def test_own_deals_of_another_size_do_not_count(s): s.assertEqual(s.rul(s.won(12,'90000')+[['A','800','Proposal',ago(60),'','x']])['A'],NONE)
    def test_out_never_before_ask(s):
        # five wins of 100 days and seven of 1 day: three quarters by day 100, twice the average is only 84.5
        w=s.won(12,'900',(1,100,1,100,1,100,1,100,1,100,1,1)); f=lambda n: s.rul(w+[['A','800','Proposal',ago(n),'','x']]).get('A')
        s.assertIsNone(f(90)); s.assertIsNone(f(100)); s.assertEqual(f(101),OUT)
    def test_average_not_middle(s):
        # nine wins of 10 days and three of 100: the average is 32.5, so the last day is 65, and the middle of 10 is not used
        w=s.won(12,'900',(10,10,10,100)); f=lambda n: s.rul(w+[['A','800','Proposal',ago(n),'','x']]).get('A'); s.assertEqual(f(65),ASK); s.assertEqual(f(66),OUT)
    def test_expected_dates_are_not_own_history(s):
        h=H[:4]+['Expected close date','Next step']; s.assertEqual(s.rul(s.won(12,'900')+[['A','800','Proposal',ago(60),'','x']],head=h)['A'],NONE); s.assertIn('only an expected date',s.o)
    G=['Deal','Amount','Stage','Created','Close Date','Next step','Solicitation date']
    def gov(s,n,amt,trade='5617',cl='',**k): return s.rul([['A',amt,'Proposal',ago(900),cl,'x',ago(n)]],'--sells','government',*(['--trade',trade] if trade else []),head=s.G,**k).get('A')
    def test_government_needs_both_days(s):
        # janitorial: $50K to $250K middle 40, nine in ten 82, late day 112. $1M to $10M middle 68, nine in ten 271
        for n,x in ((40,None),(41,ASK),(83,ASK),(112,ASK),(113,OUT)): s.assertEqual(s.gov(n,60000),x,n)
        for n,x in ((68,None),(69,ASK),(113,ASK),(271,ASK),(272,OUT)): s.assertEqual(s.gov(n,2000000),x,n)
    def test_government_trades_and_sizes(s):
        for t,amt,mid,out in (('5415',10000,21,82),('541511',250000,26,95),('2382',49999,31,104),('Waste collection',300000,40,99),('5417',1000000,164,705),('2362',10000000,97,216)): s.assertIsNone(s.gov(mid,amt,t)); s.assertEqual(s.gov(mid+1,amt,t),ASK); s.assertEqual(s.gov(out,amt,t),ASK); s.assertEqual(s.gov(out+1,amt,t),OUT,(t,amt))
    def test_government_silence(s):
        for amt,t in ((9999,'5617'),(10000001,'5617'),(300000,'2383'),(2000000,'5621'),(60000,None)): s.assertEqual(s.gov(800,amt,t),NONE,(amt,t))
        s.assertEqual(s.rul([['A','60000','Proposal',ago(900),'','x']],'--sells','government','--trade','5617')['A'],NONE); s.assertIn("buyer's request was posted is not in the file",s.o)
        for t in ('construction','8111','zebra'): s.assertEqual(s.sh([['A','60000','Proposal',ago(900),'','x',ago(9)]],'--sells','government','--trade',t,head=s.G)[0],2,t)
        s.assertEqual(s.sh([['A','5','Proposal',ago(9),'','x']],'--trade','5617')[0],2)
    def test_government_past_its_date(s): s.assertEqual(s.gov(30,60000,cl=ago(300)),ASK); s.assertEqual(s.gov(500,60000,cl=ago(300)),OUT); s.assertEqual(s.gov(500,60000,None,cl=ago(300)),ASK)
    def test_late_government_deals_never_use_own_wins(s):
        w=[['W%d'%i,'60000','Closed Won',ago(300),ago(295),'x',ago(300)] for i in range(12)]; g=('--sells','government','--trade','5617')
        r=s.rul(w+[['A','60000','Proposal',ago(900),ago(3),'x',ago(30)],['B','60000','Proposal',ago(900),'','x',ago(30)]],*g,head=s.G); s.assertEqual((r['A'],r['B']),(ASK,OUT))
    def test_only_the_sources_that_were_used_are_named(s):
        s.one(200,'600000','--sells','software'); s.assertIn('Visionary',s.o); s.assertNotIn('Revspire',s.o)
        s.one(200,'60000','--sells','software'); s.assertIn('Revspire',s.o); s.assertNotIn('Visionary',s.o)
        s.rul([['A','900','Proposal',ago(20),ago(5),'x']],'--sells','quotes'); s.assertIn('Level',s.o); s.assertNotIn('Ebsta',s.o)
        s.gov(30,60000,None,cl=ago(5)); s.assertNotIn('Ebsta',s.o)
    def test_quotes_never_use_own_wins(s): s.assertEqual(s.rul(s.won(12,'900')+[['A','900','Proposal',ago(20),'','x']],'--sells','quotes'),{'A':ASK}); s.assertIn('Level',s.o)
    def test_government_limits_are_for_dollars_only(s):
        g=('--sells','government','--trade','5617'); s.assertEqual(s.rul([['A','$60,000','Proposal',ago(900),'','x',ago(900)]],*g,head=s.G),{'A':OUT})
        s.assertEqual(s.rul([['A','€60,000','Proposal',ago(900),'','x',ago(900)]],*g,head=s.G),{'A':NONE}); s.assertIn('the government record is in US dollars',s.o)
    def test_a_plain_close_date_is_disclosed(s): s.rul(s.won(12,'900')+[['A','800','Proposal',ago(60),'','x']]); s.assertIn('was read as the day your won deals were signed',s.o)
    def test_a_date_ahead_is_an_answer(s):
        for k in ('software','services','quotes'): s.assertEqual(s.rul([['A','900','Proposal',ago(900),ago(-3),'x']],'--sells',k),{})
        s.assertIsNone(s.gov(800,60000,cl=ago(-3)))
    def test_what_is_missing_is_said(s):
        s.assertEqual(s.one(900,900),NONE); s.assertIn('Say what the company sells',s.o)
        s.assertEqual(s.rul([['A','900','Proposal','','','x']],'--sells','services')['A'],NONE); s.assertIn('the day the deal was opened is not in the file',s.o)
        s.assertEqual(s.one(900,'','--sells','software'),NONE); s.assertEqual(s.one(900,'€900','--sells','software'),NONE); s.assertIn('in US dollars',s.o); s.assertEqual(s.one(900,'€900','--sells','services'),OUT)
        s.assertEqual(s.one(-5,900,'--sells','services'),NONE)
    def test_sources_and_warning_stand_beside_it(s):
        for a,w in ((('software',9000),'revspire.io'),(('software',900000),'visionary-marketing.co.uk'),(('services',900),'spiresearch.com'),(('quotes',900),'levelcfo.com')): s.one(900,a[1],'--sells',a[0]); s.assertIn(w,s.o); s.assertIn('Take it for what it is, a rough estimate.',s.o); s.assertIn('Nothing is closed',s.o)
        s.gov(800,60000); s.assertIn('usaspending.gov',s.o); s.assertIn('nothing about private buyers',s.o); s.assertNotIn('rough estimate',s.o)
        s.rul(s.won(12,'900')+[['A','800','Proposal',ago(60),'','x']]); s.assertNotIn('rough estimate',s.o)
    def test_the_spread_between_sources_is_worded_as_measured(s):
        # manufacturers: 37 days (Pipedrive, released 2018) against 130 (Focus Digital, 2026), see docs/Where-the-Deal-Limits-Come-From.md
        s.one(200,'60000','--sells','software'); s.assertIn('they often differ by 30 percent or more, for manufacturers by more than three times.',s.o); s.assertNotIn('in some groups',s.o)
    def test_a_missing_trade_says_how_to_name_it(s): s.assertEqual(s.gov(800,60000,None),NONE); s.assertIn('the trade was not given. Name it with --trade, in words or by its four-digit NAICS number',s.o)
    def test_other_currencies_do_what_the_guide_says(s):
        e='\u20ac60,000'; g=('--sells','government','--trade','5617'); so,se,qu=(('--sells',k) for k in ('software','services','quotes')); own=[['W%d'%i,e,'Closed Won',ago(300),ago(290),'x',ago(300)] for i in range(12)]
        f=lambda n,cl,a,w=[],day=D: s.rul(w+[['A',e,'Proposal',ago(n),cl,'x',ago(n)]],*a,head=s.G,day=day).get('A')
        for a in (so,g,()): s.assertEqual(f(900,'',a),NONE,a)
        for a in (so,se,g,()): s.assertIsNone(f(10,'',a,own),a); s.assertEqual(f(900,'',a,own),OUT,a)
        for n,x in ((120,None),(121,ASK),(180,ASK),(181,OUT)): s.assertEqual(f(n,'',se),x,n)
        for w in ([],own):
            for n,x in ((7,None),(8,ASK),(900,ASK)): s.assertEqual(f(n,'',qu,w),x,n)
    def test_late_deals_in_other_currencies(s):
        e='\u20ac60,000'; g=('--sells','government','--trade','5617'); r=[['A',e,'Proposal',ago(900),ago(300),'x',ago(900)]]
        for a,x in ((('--sells','software'),OUT),(('--sells','services'),OUT),((),OUT),(('--sells','quotes'),ASK),(g,ASK)):
            shutil.rmtree(os.path.join(s.d,'vwcg-os-data'),True); s.assertEqual(s.rul(r,*a,head=s.G,day=D-dt.timedelta(days=20))['A'],ASK,a); s.assertEqual(s.rul(r,*a,head=s.G)['A'],x,a)
    def test_no_sign_is_dollars_and_two_currencies_are_refused(s):
        s.assertEqual(s.one(900,'60000','--sells','software'),OUT); s.assertEqual(s.one(900,'\u20ac60000','--sells','software'),NONE)
        c,o,x=s.sh([['A','$900','Proposal',ago(9),'','x'],['B','\u20ac900','Proposal',ago(9),'','x']]); s.assertNotEqual(c,0); s.assertIn('mixes currencies',o+x)
    def test_amounts_without_a_sign_are_named_when_a_dollar_limit_used_them(s):
        w='carry no currency sign, so they were read as US dollars'; f=lambda n,amt,*a,**k: (s.one(n,amt,*a,**k),s.o.count(w))
        s.assertEqual(f(900,'60000','--sells','software'),(OUT,1)); s.assertEqual(f(3,'60000','--sells','software'),(None,1))          # also when the limit let the deal pass
        s.assertEqual(f(900,'$60000','--sells','software'),(OUT,0)); s.assertEqual(f(900,'\u20ac60000','--sells','software'),(NONE,0))
        s.assertEqual(f(900,'60000','--sells','software',head=['Deal','Amount (USD)']+H[2:]),(OUT,0))
        for k in ('services','quotes'): s.assertEqual(f(900,'60000','--sells',k)[1],0,k)                                             # these limits do not use the amount
        s.assertEqual(f(900,'','--sells','software'),(NONE,0)); s.rul([['A','60000','Proposal',ago(900),ago(300),'x']],'--sells','software'); s.assertNotIn(w,s.o)
        s.rul(s.won(12,'60000')+[['A','60000','Proposal',ago(400),'','x']],'--sells','software'); s.assertNotIn(w,s.o)               # own days, no dollar limit
        s.gov(800,60000); s.assertIn(w,s.o); s.gov(800,'$60000'); s.assertNotIn(w,s.o)
    def test_where_a_currency_is_read_from(s):
        so=('--sells','software'); h=['Deal','Amount (EUR)']+H[2:]; s.assertEqual(s.one(900,'60000',*so,head=h),NONE)                              # the heading names it
        s.assertEqual(s.rul([['A','60000','Proposal',ago(900),'','x'],['B','\u20ac60000','Proposal',ago(900),'','x']],*so),{'A':NONE,'B':NONE})   # one sign counts for the column
        r=[['A','60000','Proposal',ago(900),'','x','EUR']]; s.assertEqual(s.rul(r,*so,head=H+['Currency']),{'A':OUT}); s.assertIn('read as US dollars',s.o)   # a separate column is not read
    def test_the_file_is_never_changed_and_no_deal_is_closed(s):
        r=[['A','$60000','Proposal',ago(900),ago(300),'x',ago(900)],['B','$60000','Proposal',ago(900),'','x',ago(900)],['C','$60000','Proposal',ago(9),ago(-9),'x',ago(9)]]; p=os.path.join(s.d,'d.csv')
        for a in ((),('--sells','software'),('--sells','services'),('--sells','quotes'),('--sells','government','--trade','5617')):
            shutil.rmtree(os.path.join(s.d,'vwcg-os-data'),True); s.rul(r,*a,head=s.G,day=D-dt.timedelta(days=20))
            with open(p,'rb') as h: before=h.read()
            for day in (D-dt.timedelta(days=20),D):
                q=subprocess.run([sys.executable,V,'run','M06',p,*a,'--today',day.isoformat()],cwd=s.d,capture_output=True,text=True,encoding='utf-8'); s.assertEqual(q.returncode,0,q.stderr)
                with open(p,'rb') as h: s.assertEqual(h.read(),before,a)
                s.assertEqual(sorted(os.listdir(s.d)),['d.csv','vwcg-os-data']); s.assertIn('Your open pipeline says $180,000',q.stdout)               # all three still count as open
            if a!=('--sells','quotes'): s.assertIn(OUT,q.stdout,a)
    def test_projects_without_a_sign_are_named_too(s):
        w='carry no currency sign, so they were read as US dollars'
        for amt,n in (('600000',1),('$600000',0),('\u20ac600000',0)):
            p=os.path.join(s.d,'p.csv')
            with open(p,'w',newline='',encoding='utf-8') as h: csv.writer(h).writerows([['Project','Budget','Spent','Previous checkpoint','Latest checkpoint'],['Big',amt,'','green','green']])
            q=subprocess.run([sys.executable,V,'run','M08',p,'--today',D.isoformat()],cwd=s.d,capture_output=True,text=True,encoding='utf-8'); s.assertEqual(q.returncode,0,q.stderr); s.assertEqual(q.stdout.count(w),n,amt)
    def test_the_government_note_claims_only_what_is_known(s): s.gov(800,60000); s.assertIn('Many small wins in it have no request date.',s.o); s.assertNotIn('typed by',s.o)
    def test_published_numbers_stay(s):
        import re; r=s.won(12,'900')+[['A','800','Proposal',ago(400),ago(200),'x'],['B','500','Proposal',ago(400),'','x'],['C','700','Proposal',ago(4),ago(-40),'x']]; k=lambda o: re.findall(r'\*\*Your open.*?\*\*|Hygiene score.*|Win rate.*',o)
        s.assertEqual(k(s.go(r)),k(s.go(r,'--sells','software'))); s.assertIn('$1,500 is left',s.go(r))
    def test_deals_typed_in_after_the_win(s): s.assertEqual(s.rul(s.won(12,'900',(0,0,0,1))+[['A','800','Proposal',ago(60),'','x']])['A'],NONE); s.assertIn('typed in afterwards',s.o)
    def test_closed_deals_get_no_ruling(s): s.assertEqual(s.rul([['L','900','Closed Lost',ago(900),ago(800),''],['W','900','Closed Won',ago(900),ago(800),'']]),{})
unittest.main()
