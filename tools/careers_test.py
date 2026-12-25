"""Careers page against the real local portal"""
import sqlite3,glob,json,threading,http.server,functools,sys
from playwright.sync_api import sync_playwright
bad=0
def T(k,c,i=''):
    global bad
    if not c: bad+=1; print('FAIL',k,str(i)[:300])
fs=[x for x in glob.glob('/tmp/state/**/*.sqlite',recursive=True) if 'metadata' not in x]
for f in fs:
    db=sqlite3.connect(f,timeout=20)
    if db.execute("select 1 from sqlite_master where name='applicants'").fetchone(): break
P=[{'id':'teacher','t':'Mathematics Teacher For Class 4, 5 And 6','on':True,'web':True,'kind':'Part Time','place':'Online','seats':2,'until':'2099-01-31','pay':'','about':'You teach mathematics in live online classes.\nTwo to four classes a week, in the evening.','w':'teacher','reqs':[{'id':'uni','t':'University Study','k':'words','w':'university','must':True},{'id':'exp','t':'Teaching Experience','k':'years','n':1,'must':False}]},{'id':'office','t':'Office Staff','on':True,'web':True,'about':'Work in the office of QEC.','w':'office','reqs':[]},{'id':'secret','t':'Not Shown','on':True,'web':False,'w':'','reqs':[]}]
def setp(p): db.execute("insert or replace into settings(name,value) values('job_posts',?)",(json.dumps(p),)); db.commit()
open('/tmp/My CV.pdf','wb').write(b'%PDF-1.4 '+b'x'*3000); open('/tmp/big.pdf','wb').write(b'%PDF-1.4 '+b'x'*5200000); open('/tmp/x.txt','w').write('hi')
with sync_playwright() as p:
    br=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--host-resolver-rules=MAP *.localhost 127.0.0.1'])
    for w in (320,375,430,768,1024,1100,1366,1920):
        cx=br.new_context(viewport={'width':w,'height':900}); pg=cx.new_page(); pg.add_init_script("window.QEC_CORE='http://student.localhost:8787/api/web/'"); errs=[]; pg.on('pageerror',lambda e:errs.append(e.message)); setp(P)
        wide=lambda n:T('%d %s wide'%(w,n),not pg.evaluate("document.documentElement.scrollWidth>innerWidth+1"))
        pg.goto('http://localhost:8123/careers.html'); pg.wait_for_selector('.job'); T('two positions',pg.locator('.job').count()==2 and 'Not Shown' not in pg.inner_text('#main')); wide('list'); hd=pg.evaluate("(()=>{const n=document.querySelector('.topbar-in');return n.scrollWidth>n.clientWidth+1||document.querySelector('.topbar').offsetHeight>110})()"); T('%d menu fits'%w,not hd)
        if w in(375,1366): pg.wait_for_timeout(500); pg.screenshot(path='/tmp/car%d.png'%w,full_page=True)
        T('mail link','recruit@qecacademy.com?subject=Application' in pg.get_attribute('.job .btn-ghost >> nth=0','href')); pg.click('.job .btn-amber >> nth=0'); T('position is chosen',pg.input_value('#j-post')=='teacher'); pg.click('#job-form [type=submit]'); T('nothing without a CV',pg.locator('.field.invalid').count()>=5); wide('errors')
        if w in(375,1366,768):
            pg.fill('#j-name','Web Person'); pg.fill('#j-phone','01755123456'); pg.fill('#j-email','web%d@gmail.com'%w); pg.fill('#j-study','BSc, Dhaka University'); pg.fill('#j-years','2'); pg.set_input_files('#j-cv','/tmp/x.txt'); pg.click('#job-form [type=submit]'); pg.wait_for_timeout(300); T('wrong file',pg.locator('.field.invalid #j-cv').count()==1)
            pg.set_input_files('#j-cv','/tmp/big.pdf'); pg.click('#job-form [type=submit]'); pg.wait_for_timeout(300); T('too large','5 MB' in pg.inner_text('.field.invalid .err'),pg.inner_text('#job-form')); pg.set_input_files('#j-cv','/tmp/My CV.pdf'); pg.click('#job-form [type=submit]'); 
            try: pg.wait_for_selector('#job-done.show',timeout=15000)
            except Exception: T('sent',False,pg.inner_text('#job-form')[-300:]+str(pg.inner_text('body')[-200:]))
            r=db.execute("select post,src,st from applicants where email=?",('web%d@gmail.com'%w,)).fetchall(); db.commit(); T('one application',r==[('teacher','form','new')],r); wide('done')
        setp([]); pg.goto('http://localhost:8123/careers.html'); pg.wait_for_selector('.job-none'); T('no form when nothing is open',not pg.is_visible('#job-form')); wide('none')
        if w==1100:
            for u in ('index.html','contact.html','about.html'): pg.goto('http://localhost:8123/'+u); wide(u)
        T('%d errors'%w,not errs,errs); cx.close()
    setp(P)
print('careers issues',bad)
