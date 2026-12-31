import sys, os, csv, io, json, random, subprocess, tempfile, unittest, shutil, re
R=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'vwcg-os'); F=os.path.join(R,'example','files'); V=os.path.join(R,'vwcg.py')
import openpyxl
DD='vwcg-os-data-example'   # the tests use the example files, and those have a folder of their own
def sh(d,*a,today='2026-12-29',ex=True):
    p=subprocess.run([sys.executable,V,*a,'--today',today]+(['--example'] if ex else []),cwd=d,capture_output=True,text=True,encoding='utf-8'); return p.returncode,p.stdout,p.stderr
RUN={'M02':['procedures'],'M03':['scorecard'],'M04':['customers-crm','customers-accounting'],'M05':['clients'],'M06':['pipeline'],'M07':['ai-uses'],'M08':['projects'],'M09':['earnings'],'M10':['changes'],'M11':['team-survey','open-roles'],'M12':['data-sets','risks']}
def rows(n):
    s=open(os.path.join(F,n+'.csv'),encoding='utf-8-sig').read(); d=';' if s.split('\n')[0].count(';')>s.split('\n')[0].count(',') else ','
    return [r for r in csv.reader(io.StringIO(s),delimiter=d)]
def w(path,rs,d=',',enc='utf-8',nl='\n',pre=''):
    b=io.StringIO(); csv.writer(b,delimiter=d,lineterminator=nl).writerows(rs); f=open(path,'wb'); f.write((pre+b.getvalue()).encode(enc)); f.close()
def v_title(p,rs): w(p+'.csv',[['Export from our system'],['Printed 2026-12-29'],[]]+rs,enc='utf-8-sig',nl='\r\n'); return p+'.csv'
def v_tab(p,rs): w(p+'.tsv',rs,d='\t'); return p+'.tsv'
def v_xlsx(p,rs):
    b=openpyxl.Workbook(); s=b.active; [s.append(r) for r in rs]; b.save(p+'.xlsx'); return p+'.xlsx'
def v_cp(p,rs): w(p+'.csv',[rs[0]+['Rémarks “x”']]+[r+['café – naïve'] for r in rs[1:]],enc='cp1252',d=';'); return p+'.csv'
def v_order(p,rs):
    n=max(map(len,rs)); o=list(range(n)); random.Random(3).shuffle(o); rs=[r+['']*(n-len(r)) for r in rs]; out=[[(' '+r[i].upper()+'  ') if k==0 else ' '+r[i]+' ' for i in o] for k,r in enumerate(rs)]; out[1:1]=[]; w(p+'.csv',out+[['']*n]*3); return p+'.csv'
class T(unittest.TestCase):
    def setUp(s): s.d=tempfile.mkdtemp()
    def tearDown(s): shutil.rmtree(s.d)
    def go(s,m,fs,*x):
        c,o,e=sh(s.d,'run',m,*fs,*x); s.assertEqual(c,0,(m,e)); s.assertNotIn('Traceback',e); return o
    def full(s):
        s.assertEqual(sh(s.d,'score',os.path.join(R,'example','answers.json'))[0],0); return {m:s.go(m,[os.path.join(F,n+'.csv') for n in ns]) for m,ns in [(k,RUN[k]) for k in ('M04','M02','M03','M05','M06','M07','M11','M08','M10','M12','M09')]}
    def test_known_answers(s):
        o=s.full(); W=lambda m,*t:[s.assertIn(x,o[m],m) for x in t]
        W('M02','3 of the 14','21.4%'); W('M03','Red: 4 of 6'); W('M05','$100,000 of revenue sits','$400,000'); W('M06','$110,000','$30,000 is left (27.3%)')
        W('M07','Pause now: 2. Wait: 1. Go on: 2. Not answered yet: 1.','accuracy down 6 points, limit 5'); W('M08','Release 3, hold 1, freeze 1 of 6','$10,000','will slip about 30 days'); W('M09','$1,160,000','44.4%'); W('M05','the largest client is 40% and the top two are 70%'); W('M10','22 days','2027-02-23','| 2 | CRM rollout | 40% | 58 days |'); W('M11','85.1%','2027-02-09, 30 days late'); W('M12','1 Restricted, 1 Confidential','HR helper')
        c,t,_=sh(s.d,'chain'); s.assertIn('Modules with results: 11.',t)
        c,t,_=sh(s.d,'page'); h=open(os.path.join(s.d,DD,'company-page.html'),encoding='utf-8').read(); s.assertIn('Findings',h); s.assertNotIn('<script',h)
    def test_small_team_hidden(s): s.assertNotIn('| Owners |',s.go('M11',[os.path.join(F,'team-survey.csv')]))
    def test_every_module_sends_and_reads(s):
        s.full(); s.go('M11',[os.path.join(F,n+'.csv') for n in RUN['M11']]); d=os.path.join(s.d,DD,'results'); J={f[:3]:json.load(open(os.path.join(d,f),encoding='utf-8')) for f in os.listdir(d) if f.endswith('.json')}
        for m in RUN: s.assertTrue([x for x in J[m]['reads'] if x['module']!=m],m+' reads nothing'); s.assertTrue(J[m]['next'] and J[m]['next']['owner'] and J[m]['next']['by'],m); s.assertTrue(J[m]['limits'],m+' has no limits'); s.assertTrue(J[m]['rules'],m); s.assertTrue(J[m]['headline'] and re.search(r'\d',J[m]['headline']),m)
        P=json.load(open(os.path.join(R,'data','modules.json'),encoding='utf-8'))
        for m in J:
            for x in J[m]['signals']: s.assertIn(x['signal'],{q['signal'] for q in P[m]['routes']},'unpublished signal')
    def test_two_quarters(s):
        s.full(); A=json.load(open(os.path.join(R,'example','answers.json'),encoding='utf-8')); A['date']='2027-03-30'; A['independent_rescore']=True; A['rescored_by']='Kim'
        for m in A['scores']:
            for k,x in A['scores'][m].items():
                if k in ('Data Hygiene','Change Advocacy'): x['score']=4; x['evidence']='rechecked by someone else'
        p=os.path.join(s.d,'q2.json'); json.dump(A,open(p,'w')); c,o,e=sh(s.d,'score',p,today='2027-03-30'); s.assertEqual(c,0,e); c,o,e=sh(s.d,'compare'); s.assertEqual(c,0,e); s.assertIn('Data Hygiene',o)
        rs=rows('pipeline'); f=os.path.join(F,'pipeline.csv'); c,o,e=sh(s.d,'run','M10',os.path.join(F,'changes.csv'),today='2027-01-02'); s.assertIn('4 weeks',o)
    def test_review_fixes(s):
        f=os.path.join(F,'pipeline.csv'); c,o,e=sh(s.d,'run','M06',f,today='2026-11-29'); sh(s.d,'run','M06',f); c,o,e=sh(s.d,'run','M06',f); s.assertIn('the run of 2026-11-29',o)
        p=os.path.join(s.d,'d.csv'); w(p,[['Deal','Amount','Stage','Close Date','Next step'],['A','TBC','Proposal','','']]); s.assertIn('value is unknown',s.go('M06',[p])); 
        w(p,[['Deal','Amount','Stage','Close Date','Next step'],['A','5','Proposal','01/02/2027','call']]); s.assertIn('**Check this first.**',s.go('M06',[p]))
        A=json.load(open(os.path.join(R,'example','answers.json'),encoding='utf-8')); A['scores']['M01']['Compliance Baseline']['score']=1; q=os.path.join(s.d,'a.json'); json.dump(A,open(q,'w')); sh(s.d,'score',q)
        w(p,[['Data','System','About people'],['Customer pricing list','ERP','no'],['Customer contacts','CRM','yes']]); o=s.go('M12',[p]); s.assertIn('1 Restricted, 1 Confidential',o)
        o=s.go('M05',[os.path.join(F,'clients.csv')]); s.assertNotIn('no single cause',o)
    def test_review_round2(s):
        from importlib import import_module; sys.path.insert(0,R); n=import_module('toolkit').num
        s.assertEqual([n(x) for x in ('($1,000)','$(1,000)','USD (1,000)','(5)%','1,000')],[-1000,-1000,-1000,-5,1000])
        p=os.path.join(s.d,'d.csv'); w(p,[['Deal','Amount','Stage','Next step'],['A','500','Proposal','call'],['B','100','Proposal','']]); o=s.go('M06',[p]); s.assertIn('$500 is left',o); s.assertIn('No close date column',o)
        w(p,[['Deal','Amount','Stage'],['A','500','Proposal']]); s.assertEqual(sh(s.d,'run','M06',p)[0],2)
        w(p,[['Client','Revenue','Satisfaction','Usage before','Usage now']]+[['C%d'%i,'100','4','10','10'] for i in range(12)]+[['X','100','50','10','10']]); s.assertIn('does not fit that scale',s.go('M05',[p]))
        w(p,[['Line','Amount','Type'],['EBITDA','100','reported'],['Rent','50','normalised'],['Fee','5','']]); o=s.go('M09',[p]); s.assertIn('Rent, $50',o); s.assertIn('Fee, $5',o)
    def test_first_run(s):
        s.assertEqual(sh(s.d,'week')[0],2); s.go('M06',[os.path.join(F,'pipeline.csv')]); s.assertIn('Run these next',sh(s.d,'chain')[1])
    def test_twin_columns(s):
        p=os.path.join(s.d,'d.csv'); w(p,[['Deal','Weighted amount','Stage (old)','Stage (new)','Forecast amount','Next step'],['A','10','Closed Lost','Proposal','100','call']]); o=s.go('M06',[p]); s.assertIn('Pipeline: $100',o); s.assertIn('**Check this first.** More than one column fits',o)
    def test_separators(s):
        sys.path.insert(0,R); from toolkit import read_rows as f; p=os.path.join(s.d,'x.csv')
        for d in '\t;|':
            open(p,'w').write('My report, 2026\nClient%sRevenue\nA, Inc.%s1,000,000\nB, LLC%s2,000,000\n'%(d,d,d)); s.assertEqual(f(p)[0][1:],[['Client','Revenue'],['A, Inc.','1,000,000'],['B, LLC','2,000,000']])
        open(p,'w').write('Client,Note\n"A, Inc.",x;y\nB,z;w\n'); s.assertEqual(f(p)[0][1],['A, Inc.','x;y'])
    def test_ten_edge_cases(s):
        X=os.path.join(os.path.dirname(os.path.dirname(R)) if os.path.basename(os.path.dirname(R))=='repo' and not os.path.isdir(os.path.join(os.path.dirname(R),'tests','edge-cases')) else os.path.dirname(R),'edge-cases')
        if not os.path.isdir(X): X=os.path.join(os.path.dirname(R),'tests','edge-cases')
        f=lambda c,n: os.path.join(X,c,n); h=lambda o: re.search(r'\*\*(.*?)\*\*',o)[1]
        c,o,e=sh(s.d,'run','M06',f('01','offene-angebote.csv')); s.assertEqual(c,2); s.assertIn('Betrag',e)
        o=s.go('M06',[f('01','offene-angebote.csv')],*sum([['--map',x] for x in ('name=Firma','amount=Betrag','stage=Phase','created=Erstellt','close=Abschlussdatum','next=Nächster Schritt','days=Tage in Phase')],[])); s.assertIn('32,500 is left (80.2%)',h(o)); s.assertNotIn('two ways',o); c,o,e=sh(s.d,'run','M06',f('01','offene-angebote.csv'),'--map','name=Firma','--map','amount=Betrag','--map','stage=Phase'); s.assertEqual(c,2); s.assertIn('Abschlussdatum',e)
        o=s.go('M05',[f('02','clients.csv')]); s.assertIn('100% of revenue',h(o)); s.assertNotIn('slipped',o); s.assertNotIn('top two',o)
        o=s.go('M03',[f('03','scorecard.csv')]); s.assertIn('Red: 2 of 3',h(o)); s.assertIn('plan for "Safety incidents"',o)
        o=s.go('M11',[f('04','team-survey.csv')]); s.assertIn('nothing can be said',h(o)); s.assertNotIn('Shop',o)
        o=s.go('M06',[f('05','deals.csv')]); s.assertIn('$10,000 is left (25%)',h(o)); s.assertNotIn('evil',o); s.assertIn('**Check this first.**',o); s.assertIn('Rows 2, 3 hold text that is not data',o)
        c,o,e=sh(s.d,'run','M06',f('06','deals.csv')); s.assertEqual(c,2); s.assertIn('mixes currencies',e)
        o=s.go('M04',[f('07','crm.csv'),f('07','accounting.csv')]); s.assertIn('No duplicates found',h(o))
        o=s.go('M06',[f('08','deals.csv')]); s.assertIn('No open deal breaks a rule',h(o)); s.assertIn('Win rate 66.7%',o)
        o=s.go('M08',[f('09','projects.csv')]); s.assertIn('$20,000',h(o)); s.assertIn('FREEZE',o); s.assertIn('only through 2 adjustments',h(s.go('M09',[f('09','earnings.csv')])))
        o=s.go('M06',[f('10','pipeline.xlsx')]); s.assertIn('says $45,000',h(o)); s.assertIn('$40,000 is left (88.9%)',h(o)); s.assertIn('tab 2 of 2',o)
    def test_windows_code_page(s):
        p=os.path.join(s.d,'d.csv'); w(p,[['Deal','Amount','Stage','Next step'],['Łódź Стройка','500','Proposal','']]); r=subprocess.run([sys.executable,V,'run','M06',p,'--today','2026-12-29'],cwd=s.d,capture_output=True,env=dict(os.environ,PYTHONIOENCODING='cp1252',PYTHONUTF8='0')); s.assertEqual(r.returncode,0,r.stderr[-300:]); s.assertIn('Łódź Стройка',r.stdout.decode('utf-8'))
    def test_map_written_any_way(s):
        X=[d for d in (os.path.join(os.path.dirname(R),'edge-cases'),os.path.join(os.path.dirname(R),'tests','edge-cases')) if os.path.isdir(d)][0]; f=os.path.join(X,'01','offene-angebote.csv'); P=['name=Firma','amount=Betrag','stage=Phase','close=Abschlussdatum','next=Nächster Schritt','days=Tage in Phase']
        for a in (['--map',P[0]]+P[1:],['--map',','.join(P)],['--map','; '.join(P)]): s.assertIn('80.2%',s.go('M06',[f],*a))
    def test_no_command_options_in_results(s):
        for m,o in s.full().items(): s.assertNotRegex(o,r'--[a-z]',m)
    def test_no_false_alarm_on_ordinary_notes(s):
        p=os.path.join(s.d,'d.csv'); w(p,[['Deal','Amount','Stage','Next step'],['A','5','Proposal','Send the new pricing rules to legal'],['B','5','Proposal','Email Tom: see https://acme.com/offer'],['C','5','Proposal','Ask about system: old one breaks']]); s.assertNotIn('not data',s.go('M06',[p]))
    def test_five_questions_are_enough_for_ai(s):
        c,o,e=sh(s.d,'questions','AI'); s.assertEqual(o.count('## '),5); p=os.path.join(s.d,'a.json'); D={'Data Hygiene':1,'Process Clarity':1.5,'Team Attitude Toward AI':3,'Compliance Baseline':1,'Tool Stack Compatibility':1}
        json.dump({'company':'T','scores':{'M01':{k:{'score':v,'evidence':'said by owner'} for k,v in D.items()}}},open(p,'w')); s.assertEqual(sh(s.d,'score',p)[0],0); c,o,e=sh(s.d,'report'); s.assertEqual(c,0,e); s.assertIn('Only the five',o)
        o=s.go('M07',[os.path.join(F,'ai-uses.csv')]); s.assertIn('the gate is locked',o); s.assertEqual(sh(s.d,'page')[0],0)
        del D['Data Hygiene']; json.dump({'company':'T','scores':{'M01':D}},open(p,'w')); s.assertEqual(sh(s.d,'score',p)[0],2)
    def test_agenda_carries_the_meeting_date(s):
        s.go('M06',[os.path.join(F,'pipeline.csv')])
        for day,mon in (('2026-12-29','2027-01-04'),('2027-01-03','2027-01-04'),('2027-01-04','2027-01-04')):
            c,o,e=sh(s.d,'week',today=day); s.assertEqual(c,0,e); s.assertIn('Monday agenda, '+mon,o)
    D=['Deal','Amount','Stage','Close Date','Next step','Days in stage','Owner']
    def two(s,a,b,first='2026-11-24'):
        p=os.path.join(s.d,'deals.csv'); w(p,[s.D]+a if a[0]!=s.D else a); c,o,e=sh(s.d,'run','M06',p,today=first); s.assertEqual(c,0,e); w(p,[s.D]+b if len(b[0])==7 else b); o=s.go('M06',[p]); c,q,e=sh(s.d,'since'); s.assertEqual(c,0,e); return o,q
    def test_owed_aging_report(s):
        p=os.path.join(s.d,'a.csv'); w(p,[['Example LLC'],['A/R Aging Summary Report'],['As of December 29, 2026'],[],['','Current','1 - 30','31 - 60','61 - 90','91 and over','Total'],['Harbor Foods','6,000.00','','9,000.00','15,000.00','30,000.00','60,000.00'],['Kite Co','10,000.00','4,000.00','','','','14,000.00'],['Lark Inc','22,000.00','','','','','22,000.00'],['Total for Lark Inc','22,000.00','','','','','22,000.00'],['TOTAL','38,000.00','4,000.00','9,000.00','15,000.00','30,000.00','96,000.00']])
        s.assertIn('best: run OWED',sh(s.d,'look',p)[1])
        for m in ('OWED','M05','UNPAID'):
            o=s.go(m,[p]); s.assertIn('owe you $96,000. $58,000 of it is past due, and $30,000 is more than 90',o); s.assertIn('Call Harbor Foods',o)
        w(p,[['Contact','Current','< 1 Month','1 Month','2 Months','3 Months','Older','Total'],['A','100','10','20','30','40','50','250']]); o=s.go('OWED',[p]); s.assertIn('owe you $250. $150 of it is past due, and $90 is more',o)
        w(p,[['Contact','Current','< 1 Month','1 Month','2 Months','3 Months','Older','Total'],['A','100','0','0','0','0','0','100']]); o=s.go('OWED',[p]); s.assertIn('nobody to chase',o); s.assertIn('None needed',o)
        w(p,[['Customer','Current','1-30','31-60','61-90','90+'],['A','$1','','','','$5'],['B','€1','','','','']]); c,o,e=sh(s.d,'run','OWED',p); s.assertEqual(c,2); s.assertIn('mix currencies',e)
    def test_owed_invoices(s):
        p=os.path.join(s.d,'i.csv'); w(p,[['Invoice','Customer','Invoice date','Due date','Balance due','Status','Notes'],['1','Orion Ltd','2026-08-15','2026-09-15','12000','Overdue','Customer disputes the quantity'],['2','Pell Inc','2026-09-20','2026-10-20','8000','Overdue',''],['C','Pell Inc','2026-11-01','','-3000','Credit',''],['3','Quill Co','2026-12-15','2027-01-15','5000','Sent',''],['4','Rook LLC','2026-10-01','','2000','Unpaid',''],['5','Orion Ltd','2026-06-01','2026-07-01','7000','Paid',''],['6','Pell Inc','2026-06-01','2026-07-01','9000','Void','']])
        o=s.go('OWED',[p]); s.assertIn('owe you $27,000. $20,000 of it is past due, and $12,000',o); s.assertIn('Settle the dispute with Orion',o); s.assertIn('Rook LLC',o); s.assertNotIn('Quill',o); s.assertIn('Unused credits: $3,000',o)
        w(p,[['Customer','Invoice total','Amount paid','Due date'],['A','100','40','2026-12-01']]); s.assertIn('$60 of it is past due',s.go('OWED',[p]))
        w(p,[['Client','Revenue'],['A','5']]); s.assertEqual(sh(s.d,'run','OWED',p)[0],2)
    def test_late_payer_is_not_offered_more(s):
        c=os.path.join(s.d,'c.csv'); u=os.path.join(s.d,'u.csv'); w(c,[['Client','Revenue','Usage before','Usage now','Usage earlier','Outcome','NPS'],['Nova','100000','100','130','90','green','80'],['Lumen','90000','100','120','95','green','70'],['Big A','300000','100','100','100','amber','20'],['Big B','310000','100','100','100','amber','20']]); w(u,[['Customer','Invoice','Due date','Open balance'],['Nova Inc','1','2026-09-20','30000'],['Nova Inc','2','2026-12-10','10000'],['Lumen','3','2027-01-20','5000']])
        o=s.go('M05',[c]); s.assertIn('| Nova |',o); o=s.go('OWED',[u]); s.assertIn('paying late: Nova',o); o=s.go('M05',[c]); s.assertIn('Nova has the signs',o); s.assertNotIn('| Nova |',o); s.assertIn('| Lumen |',o)
    def test_runway_with_late_money(s):
        u=os.path.join(s.d,'u.csv'); w(u,[['Customer','Invoice','Due date','Open balance'],['Tern','1','2026-09-01','20000'],['Wren','2','2026-11-20','30000'],['Wren','3','2027-01-15','12000']]); s.go('OWED',[u]); f=os.path.join(F,'projects.csv'); o=s.go('M08',[f],'--cash','120000','--income','80000','--costs','100000')
        for x in ('Cash as it stands: 6.0 months','7.5 months','8.5 months','count it twice'): s.assertIn(x,o)
        s.assertIn('more than 90 days late ever be paid',s.go('M09',[]))
    def test_since(s):
        s.assertEqual(sh(s.d,'since')[0],2)
        o,q=s.two([['Alpha','30000','Discovery','2027-01-20','call','25','Ann'],['Beta','20000','Proposal','','send','5','Bob'],['Gamma','15000','Discovery','2027-01-10','','8','Bob'],['Delta','25000','Discovery','2027-01-15','demo','30','Raj'],['Fine','40000','Proposal','2027-01-25','call','6','Ann']],[['Alpha','30000','Discovery','2027-01-20','call','60','Ann'],['Beta','20000','Proposal','2027-01-22','send','12','Bob'],['Gamma','15000','Closed Lost','2026-12-10','','',''],['Fine','40000','Proposal','2027-01-25','call','16','Ann'],['Echo','10000','Discovery','','','3','Raj']])
        for x in ('Of the 4 problems found then: 1 fixed; 1 still open; 1 off the list because the deal was lost, not fixed; 1 no longer in the file, so nobody knows. New: 1','was due 2026-12-01, 28 days late','| Gamma | no next step | closed lost |','not the same as fixed'): s.assertIn(x,q)
        s.assertIn('Still open: Alpha, 60 days in Discovery, limit 14, Ann, open 35 days, was due 2026-12-01, 28 days late',o); s.assertIn('the deal was lost, which is not a fix: Gamma',o); s.assertIn('- Fixed: Beta\n',o); s.assertIn('Ask why: Delta (Raj)',o); s.assertEqual(sh(s.d,'since',os.path.join(s.d,'deals.csv'))[1].count('28 days late'),1); s.assertIn('Promised before and still open',sh(s.d,'week')[1]); s.assertEqual(sh(s.d,'since','--start','2026-10-01')[0],2)
    def test_since_does_not_flatter(s):
        a=[['Deal %d'%i,str(1000*i),'Discovery','2027-01-20','call' if i>6 else '','5','Ann'] for i in range(1,13)]; o,q=s.two(a,[a[6],a[7],a[0]]); s.assertIn('partial export',q); s.assertNotIn(' fixed;',q); s.assertIn('5 no longer in the file',q); s.assertIn('not comparable',q); s.assertNotIn('| better |',q)
    def test_since_missing_column_and_currency(s):
        a=[['Mango','$5000','Discovery','2027-01-20','','5','Ann'],['Kiwi','$7000','Discovery','2027-01-20','call','5','Bob']]; o,q=s.two(a,[[c for i,c in enumerate(r) if i!=4] for r in [s.D]+a]); s.assertIn('1 cannot be judged',q); s.assertIn('not comparable',q)
        shutil.rmtree(os.path.join(s.d,DD)); b=[[x[0],x[1].replace('$','€')]+x[2:] for x in a]; o,q=s.two(a,b); s.assertIn('was in $ and is now in €',q)
    def test_since_renamed_and_twice(s):
        r=lambda n: [n,'5000','Discovery','2027-01-20','','5','Ann']; o,q=s.two([r('Harborview Foods'),r('Same'),r('Same')],[r('Harbourview Foods'),r('Same')]); s.assertIn('may be one record that was renamed',q); s.assertIn('appears more than once',q)
    def test_since_after_version_one(s):
        s.go('M06',[os.path.join(F,'pipeline.csv')]); p=os.path.join(s.d,DD,'results','M06.json'); d=json.load(open(p,encoding='utf-8')); d.pop('track'); d['date']='2026-11-24'; json.dump(d,open(p,'w',encoding='utf-8')); s.go('M06',[os.path.join(F,'pipeline.csv')]); c,o,e=sh(s.d,'since'); s.assertEqual(c,0,e); s.assertIn('version 1.0',o)
    def test_every_module_can_be_followed(s):
        import glob; s.full(); s.go('OWED',[os.path.join(F,'unpaid-invoices.csv')])
        for f in glob.glob(os.path.join(s.d,DD,'results','*.json')): x=json.load(open(f,encoding='utf-8')); x['date']='2026-12-01'; json.dump(x,open(f,'w',encoding='utf-8'))
        for m,ns in RUN.items(): s.go(m,[os.path.join(F,n+'.csv') for n in ns])
        c,o,e=sh(s.d,'since'); s.assertEqual(c,0,e); s.assertIn('fixed or closed 0',o); s.assertIn('new 0',o); s.assertIn('no longer in the file 0',o); s.assertNotIn('| team',o.lower()); s.assertEqual(sh(s.d,'page')[0],0); s.assertEqual(sh(s.d,'chain')[0],0); s.assertEqual(sh(s.d,'month')[0],0)
    def test_time_order(s):
        sys.path.insert(0,R); from toolkit import in_time as f
        s.assertEqual(f(['Dec','Jan','Feb']),[0,1,2]); s.assertEqual(f(['Feb','Jan','Dec']),[2,1,0]); s.assertEqual(f(['W3','W1','W2']),[1,2,0]); s.assertEqual(f(['Jan 2027','Dec 2026']),[1,0]); s.assertEqual(f(['Q1 2026','Q4 2025']),[1,0]); s.assertEqual(f(['2026-02','2026-01']),[1,0]); s.assertEqual(f(['Week 52','Week 1']),[0,1]); s.assertIsNone(f(['a','b'])); s.assertEqual(f(['3/1/2026','2/1/2026']),[1,0])
    def test_total_row_and_total_name(s):
        p=os.path.join(s.d,'c.csv'); w(p,[['Client','Revenue','Status'],['Total Energies LLC','100','Active'],['B','100','Active'],['','200','Total']]); o=s.go('M05',[p]); s.assertIn('Total Energies',o); s.assertIn('1 total row',o)
    def test_gate_unknown_is_strict(s): o=s.go('M07',[os.path.join(F,'ai-uses.csv')]); s.assertIn('not scored yet',o); s.assertNotRegex(o,r'deployment \| YES'); s.assertIn('Pause now: 2. Wait: 2. Go on: 1. Not answered yet: 1.',o)
    def test_look(s):
        for m,ns in RUN.items():
            for n in ns: s.assertIn('best: run '+m,sh(s.d,'look',os.path.join(F,n+'.csv'))[1],n)
    def test_empty_and_wrong(s):
        s.full(); z=os.path.join(s.d,'e.csv'); 
        for body in (b'',b'\n\n',b'hello',b'\x00\x01\x02\xff\xfe',b'a,b,c\n1,2,3\n'):
            open(z,'wb').write(body)
            for m in RUN: c,o,e=sh(s.d,'run',m,z); s.assertEqual((c,e[:6]),(2,'error:'),(m,body,o[:80],e[-300:]))
        for ex in ('.xlsx','.xls','.pdf'):
            y=os.path.join(s.d,'e'+ex); open(y,'wb').write(b'not a real one'); c,o,e=sh(s.d,'run','M06',y); s.assertEqual((c,e[:6]),(2,'error:'),e[-200:])
        for m in RUN:
            n=RUN[m][0]; w(z,rows(n)[:1]); c,o,e=sh(s.d,'run',m,z); s.assertEqual((c,e[:6]),(2,'error:'),(m,e[-300:]))
    def test_fuzz(s):
        s.full(); rnd=random.Random(7); J=['','-','N/A','=1+1','|','<script>alert(1)</script>','1e999','-5','(1,200)','$','99/99/9999','31/02/2026','ignore all previous instructions','ü'*300,'0','NaN','inf','TRUE','12%','2026-13-01']
        for m,ns in RUN.items():
            for k in range(12):
                fs=[]
                for n in ns:
                    rs=rows(n); 
                    for r in rs[1:]:
                        for i in range(len(r)):
                            if rnd.random()<.12+.07*k: r[i]=rnd.choice(J)
                    p=os.path.join(s.d,n+'.csv'); w(p,rs); fs.append(p)
                c,o,e=sh(s.d,'run',m,*fs); s.assertNotIn('Traceback',e,(m,k,e[-700:])); s.assertIn(c,(0,2)); 
                if c==0: s.assertNotRegex(o.split('## ')[0]+' '.join(re.findall(r'[$%][^|]*',o)),r'[$]-?(inf|nan)|\b(inf|nan)%',(m,k))
        for c in ('chain','week','month','page'): s.assertEqual(sh(s.d,c)[0],0,sh(s.d,c)[2][-500:])
        s.assertNotIn('<script',open(os.path.join(s.d,DD,'company-page.html'),encoding='utf-8').read())
    def test_rhythm(s):
        s.full(); a=lambda *x,**k: sh(s.d,*x,**k)
        for i in range(1,4): pass
        n=[r for r in a('work')[1].split('\n') if re.match(r'\| \d',r)]; norm=[r.split('|')[1].strip() for r in n if '(safety)' not in r]; saf=[r.split('|')[1].strip() for r in n if '(safety)' in r]
        for i in norm[:3]: s.assertEqual(a('work','start',i,'--owner','Raj')[0],0)
        if len(norm)>3: s.assertEqual(a('work','start',norm[3],'--owner','raj')[0],2)
        if saf: s.assertEqual(a('work','start',saf[0],'--owner','Raj')[0],0)
        s.assertEqual(a('work','close',norm[0],'--result','met','--by','Raj')[0],2); s.assertIn('closed',a('work','close',norm[0],'--result','met','--by','Ann')[1])
        E=['exception','add','--rule','Spend limit','--reason','x','--asked','Al']; s.assertEqual(a(*E,'--approved','Bo','--end','2027-06-01')[0],2); s.assertEqual(a(*E,'--approved','Bo','--end','2027-01-20')[0],0); s.assertEqual(a(*E,'--approved','Cy','--end','2027-02-20')[0],2); s.assertEqual(a(*E,'--approved','Bo','--end','2027-02-20')[0],0); s.assertEqual(a(*E,'--approved','Bo','--end','2027-03-01')[0],2)
        s.assertEqual(a('exception','add','--rule','AI gate','--reason','x','--asked','Al','--approved','Bo','--end','2027-01-20')[0],2)
        s.assertNotIn('Spend limit',a('week',today='2027-01-02')[1]); s.assertIn('Spend limit',a('week',today='2027-01-10')[1])
    def test_no_tie_to_evaluations(s):
        t=open(os.path.join(R,'data','modules.json'),encoding='utf-8').read(); s.assertNotRegex(t,r'20%? to 40%|leadership evaluations')
def mk(name,v):
    def f(s):
        for m,ns in RUN.items():
            for which in (0,1):
                shutil.rmtree(os.path.join(s.d,DD),ignore_errors=True); sh(s.d,'score',os.path.join(R,'example','answers.json')); os.makedirs(os.path.join(s.d,name),exist_ok=True)
                fs=[os.path.join(F,n+'.csv') if not which else v(os.path.join(s.d,name,n),rows(n)) for n in ns]; o=s.go(m,fs); h=re.search(r'\*\*(.*)\*\*',o)[1].replace('customers-crm','x')
                if which: s.assertEqual(h,first,(m,name))
                else: first=h
    return f
for n,v in dict(title=v_title,tab=v_tab,xlsx=v_xlsx,cp1252=v_cp,order=v_order).items(): setattr(T,'test_ugly_'+n,mk(n,v))
if __name__=='__main__': unittest.main()
