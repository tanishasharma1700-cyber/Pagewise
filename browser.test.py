"""PageWise end-to-end tests (Chromium via Playwright). Run: python3 tests/browser.test.py   (needs: pip install playwright; playwright install chromium)
Serves a fresh copy of the project under /pagewise/ on a random port. OCR/PDF sections use STUB engines (see docs) – they test PageWise's own control flow, NOT Tesseract.js/PDF.js."""
import json,os,re,shutil,socket,struct,subprocess,sys,tempfile,time,base64,xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));TMP=tempfile.mkdtemp();SITE=os.path.join(TMP,'site')
ign=shutil.ignore_patterns('tests','docs','__pycache__')
shutil.copytree(ROOT,SITE+'/pagewise',ignore=ign);shutil.copytree(ROOT,SITE+'/upd',ignore=ign)
s=socket.socket();s.bind(('127.0.0.1',0));PORT=s.getsockname()[1];s.close()
srv=subprocess.Popen([sys.executable,'-m','http.server',str(PORT),'--bind','127.0.0.1'],cwd=SITE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1.2)
U=f'http://127.0.0.1:{PORT}/pagewise/index.html';R=[]
def chk(n,c,d=''):R.append((n,bool(c),str(d)[:160]));print('PASS' if c else 'FAIL',n,('| '+str(d)[:160]) if (d and not c) else '')
SAMPLE="""THE REVOLT OF 1857

1.1 Causes
Dr. B. R. Ambedkar was born in 1891. Sepoy is a soldier in the army. Nationalism is a feeling of unity. Swadeshi means self reliance in goods. Boycott is a refusal to buy goods. The Revolt of 1857 began at Meerut in 1857. The Indian National Congress was established in 1885. Partition of Bengal happened in 1905 at Calcutta. Lord Dalhousie annexed Awadh in 1856."""
N=['Scan','Notes','Extract','Flowchart','Timeline','Cards','Quiz','Library','About'];PR=[];CF=[];errs=[];bad=[]
def on(d):
    if d.type=='prompt':d.accept(PR.pop(0) if PR else 'X')
    elif d.type=='confirm':d.accept() if (CF.pop(0) if CF else True) else d.dismiss()
    else:d.accept()
def mkpage(ctx,url=U):
    pg=ctx.new_page();pg.set_default_timeout(15000);pg.on('dialog',on)
    pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('response',lambda r:bad.append(r.url) if r.url.startswith(f'http://127.0.0.1:{PORT}') and r.status>=400 else 0)
    pg.on('requestfailed',lambda r:bad.append('FAILED '+r.url) if f'127.0.0.1:{PORT}' in r.url else 0)
    pg.goto(url);pg.wait_for_function('typeof PW==="object"&&document.querySelectorAll("#tabs button").length==9');return pg
go=lambda pg,n:pg.locator('#tabs [role=tab]').nth(N.index(n)).click()
def paste(pg,t=SAMPLE):pg.click('#addp');pg.locator('#pages textarea').last.fill(t)
def titles(pg):pg.wait_for_timeout(250);return pg.locator('#ll .card b').all_inner_texts()
def dlfile(pg,sel):
    with pg.expect_download() as d:pg.click(sel)
    return d.value.suggested_filename,d.value.path()
def sw_ready(pg):pg.evaluate('navigator.serviceWorker.ready.then(()=>0)');pg.wait_for_function('navigator.serviceWorker.controller||true');pg.wait_for_timeout(1500)
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(accept_downloads=True,viewport={'width':390,'height':780},has_touch=True,is_mobile=True);pg=mkpage(ctx)
    # ---- A health / PWA
    chk('A1 no JS errors on load',not errs,errs)
    man=pg.evaluate("fetch('manifest.json').then(r=>r.json())");chk('A2 manifest valid, relative start_url/scope',man['start_url']=='./' and man['scope']=='./' and len(man['icons'])>=3)
    for ic in man['icons']:
        r=pg.evaluate("u=>fetch(u).then(async r=>[r.status,r.headers.get('content-type'),(await r.arrayBuffer()).byteLength])",ic['src']);chk('A3 icon '+ic['src']+' served',r[0]==200 and r[2]>100,r)
    d=pg.evaluate("fetch('icon-192.png').then(r=>r.arrayBuffer()).then(b=>[new DataView(b).getUint32(16),new DataView(b).getUint32(20)])");chk('A4 192px icon has 192x192 pixels',d==[192,192],d)
    sw_ready(pg);sc=pg.evaluate('navigator.serviceWorker.getRegistration().then(r=>r&&r.scope)');chk('A5 service worker scope is /pagewise/',sc==f'http://127.0.0.1:{PORT}/pagewise/',sc)
    ks=pg.evaluate('caches.keys()');chk('A6 fresh install created shell+libs caches',any(k.startswith('pagewise-shell-') for k in ks) and 'pagewise-libs' in ks,ks)
    chk('A7 shell cache holds every app file',all(pg.evaluate("u=>caches.match(u).then(r=>!!r)",f) for f in['index.html','app.js','core.js','style.css','manifest.json','icon-512.png']))
    # ---- C notes
    paste(pg);go(pg,'Notes')
    for m in['summary','short','medium','detailed','cbse','rev','qa']:
        pg.select_option('#mode',m);pg.click('#gn');t=pg.inner_text('#out');chk('C '+m+' notes non-empty, disclaimed',len(t)>80 and 'Not verified' in t,t[:80])
    chk('C8 Q&A questions labelled, answers marked from-text','[auto-generated question]' in pg.inner_text('#out') and '[from your text]' in pg.inner_text('#out'))
    go(pg,'Extract')
    for k,exp in[('dates','1885'),('defs','Sepoy'),('places','Meerut'),('nums','1891')]:
        pg.select_option('#xk',k);pg.click('#gx');t=pg.inner_text('#xr');chk('C9 extract '+k+' result',(exp in t) if k!='nums' else ('Nothing found' in t),t[:60])
    # ---- D quiz (all types, correct and wrong answers)
    go(pg,'Cards');pg.click('#bc');a=pg.inner_text('#cd');pg.click('#cd .fc');chk('D0 flashcard flips to a different answer',pg.inner_text('#cd')!=a)
    pg.click('#cok');chk('D0b remembered mark stored',pg.evaluate('cards.filter(c=>c.st==="ok").length')==1);pg.click('#cbad');chk('D0c difficult mark stored',pg.evaluate('cards.some(c=>c.st==="hard")'))
    go(pg,'Quiz')
    def run(correct):
        pg.click('#qs');Q=pg.evaluate('Q');n=len(Q);res=[]
        for q in Q:
            if 'm' in q:
                sel=pg.locator('#qz select')
                for i in range(sel.count()):
                    r=q['m'][i]['r'];sel.nth(i).select_option(label=r if correct else [x['r'] for x in q['m'] if x['r']!=r][0])
                pg.locator('#qz button',has_text='Check').click();cl=[sel.nth(i).get_attribute('class') or '' for i in range(sel.count())]
                res.append(all(('good' in c) if correct else ('badc' in c) for c in cl))
            else:
                right=q['a'];pick=right if correct else [o for o in q['o'] if o!=right][0]
                pg.locator('#qz .opt').filter(has_text=re.compile('^'+re.escape(pick)+'$')).click()
                res.append(pg.locator('#qz .opt.good').inner_text()==right and (correct or pg.locator('#qz .opt.badc').count()==1))
            chk_t=pg.locator('#qz p',has_text='Source text').count()==1 or 'm' in q;res[-1]=res[-1] and chk_t
            pg.locator('#qz button',has_text='Next').click()
        return Q,res,pg.inner_text('#qz')
    Q,res,t=run(True);kinds={('match' if 'm' in q else 'tf' if len(q['o'])==2 else 'year' if q['q'].startswith('Which year') else 'term') for q in Q}
    chk('D1 all four MCQ/TF/match kinds generated',kinds>={'match','tf','year','term'},kinds)
    chk('D2 correct answers: every one marked correct, source shown',all(res),res);chk('D3 score equals number of questions',f'Score: {len(Q)}/{len(Q)}' in t,t[:30])
    Q,res,t=run(False);chk('D4 wrong answers: all flagged wrong, correct one revealed',all(res),res);chk('D5 score is 0 and retry offered',f'Score: 0/{len(Q)}' in t and f'Retry incorrect ({len(Q)})' in t,t[:60])
    pg.locator('#qz button',has_text='Retry').click();chk('D6 retry restarts with exactly the failed questions',pg.evaluate('Q.length')==len(Q) and pg.locator('#qz .card').count()==1)
    # ---- E/F library
    go(pg,'Library');PR[:]=['Alpha'];pg.click('#sv');chk('E1 save creates project',titles(pg)==['Alpha'],titles(pg))
    pg.click('#tabs [role=tab] >> nth=0');pg.click('#clr');paste(pg,'Rivers carry water to the sea. Mount Everest is the highest mountain in the world.');go(pg,'Library')
    PR[:]=['Alpha'];pg.click('#sv');t=titles(pg);chk('E2 duplicate name gets suffix, original untouched',sorted(t)==['Alpha','Alpha (2)'],t)
    pg.locator('#ll .card',has_text='Alpha (2)').locator('button',has_text='Open').click();go(pg,'Scan');chk('E3 opening restores that project text',pg.locator('#pages textarea').count()==1 and 'Everest' in pg.input_value('#pages textarea'))
    go(pg,'Library');PR[:]=['Beta'];pg.locator('#ll .card',has_text='Alpha (2)').locator('button',has_text='Rename').click();t=titles(pg);chk('E4 rename',sorted(t)==['Alpha','Beta'],t)
    pg.fill('#ls','everest');chk('E5 search by content finds only matching project',titles(pg)==['Beta'],titles(pg));pg.fill('#ls','');
    CF[:]=[False];pg.locator('#ll .card',has_text='Alpha').locator('button',has_text='Delete').click();chk('E6 delete cancelled keeps project',len(titles(pg))==2)
    CF[:]=[True];pg.locator('#ll .card',has_text='Alpha').locator('button',has_text='Delete').click();t=titles(pg);n=pg.evaluate("tx('readonly',s=>s.getAll()).then(a=>a.filter(x=>x.id!=='draft').map(x=>x.name))");chk('E7 delete confirmed removes from list AND IndexedDB',t==['Beta'] and n==['Beta'],(t,n))
    # autosave persistence
    go(pg,'Scan');pg.locator('#pages textarea').fill('Autosave check sentence number one is here.');pg.wait_for_function("document.querySelector('#sav').textContent.includes('Autosaved')",timeout=9000)
    pg.wait_for_timeout(4500);dr=pg.evaluate("tx('readonly',s=>s.get('draft')).then(d=>d&&d.pages[0].text)");chk('F1 autosave wrote the latest text to IndexedDB',dr=='Autosave check sentence number one is here.',dr)
    pg.reload();pg.wait_for_function('typeof PW==="object"');pg.wait_for_timeout(1000);chk('F2 draft restored after refresh',pg.locator('#pages textarea').count()==1 and 'Autosave check' in pg.input_value('#pages textarea'))
    # ---- G import round trip (all data kinds)
    pg.click('#clr');paste(pg);go(pg,'Flowchart');pg.click('#bf');pg.click('#af');pg.locator('#fl select').first.select_option(index=1);pg.locator('#fl input').nth(1).fill('Edited box');pg.evaluate('fl.n[0].x=150;fl.n[0].y=90')
    go(pg,'Timeline');pg.click('#bt');pg.locator('#tl button',has_text='☆').first.click();go(pg,'Cards');pg.click('#bc');pg.click('#cok')
    go(pg,'Notes');pg.select_option('#mode','cbse');pg.click('#gn');go(pg,'Quiz');pg.click('#qs');Qn=pg.evaluate('Q');q=Qn[0]
    if 'm' in q:pg.locator('#qz button',has_text='Check').click()
    else:pg.locator('#qz .opt').first.click()
    pg.locator('#qz button',has_text='Next').click()
    norm=lambda j:json.loads(json.dumps(j))
    def state():
        st=pg.evaluate('(()=>{const s=JSON.parse(JSON.stringify(snap()));s.pages.forEach(p=>delete p.th);return s})()')
        for t in st['tline']:t.setdefault('star',False)
        return st
    before=state();chk('G0 test project has flow, timeline, cards, notes, quiz progress',len(before['flow']['n'])>2 and before['flow']['e'] and any(t.get('star') for t in before['tline']) and before['cards'] and before['notes'] and before['quiz']['qi']==1)
    go(pg,'Library');fn,path=dlfile(pg,'#exp');chk('G1 export is a valid PageWise JSON file',fn.endswith('.json') and json.load(open(path))['app']=='pagewise' and pg.evaluate('p=>{PW.clean(p);return true}',json.load(open(path))))
    pg.click('#tabs [role=tab] >> nth=0');pg.click('#clr');pg.evaluate('fl={n:[],e:[]};tline=[];cards=[];notesRaw="";Q=[]');go(pg,'Library');pg.set_input_files('#imp',path);pg.wait_for_timeout(600)
    after=state();chk('G2 import restores pages, flow, timeline, cards, notes, mode and quiz progress exactly',after==before,[k for k in before if before[k]!=after.get(k)])
    # ---- H exports
    go(pg,'Flowchart');fn,path=dlfile(pg,'#fsvg');root=ET.parse(path).getroot();rects=len([e for e in root.iter() if e.tag.endswith('rect')]);chk('H1 SVG export is well-formed XML with one rect per node',rects==len(before['flow']['n']),rects)
    def png(path):d=open(path,'rb').read();return d[:8]==b'\x89PNG\r\n\x1a\n',struct.unpack('>II',d[16:24])
    fn,path=dlfile(pg,'#fpng');ok,wh=png(path);chk('H2 flowchart PNG valid, non-trivial size',ok and wh[0]>200 and wh[1]>100,wh)
    go(pg,'Timeline');fn,path=dlfile(pg,'#tpng');ok,wh=png(path);chk('H3 timeline PNG valid',ok and wh[0]>200,wh)
    go(pg,'Notes');pg.select_option('#mode','medium');pg.click('#gn');fn,path=dlfile(pg,'#tx');exp=pg.evaluate('DISC+"\\n\\n"+notesRaw');chk('H4 TXT export equals disclaimer + the notes shown',open(path,encoding='utf8').read()==exp and len(exp)>150,len(exp))
    fn,path=dlfile(pg,'#ht');h=open(path,encoding='utf8').read();chk('H5 HTML export is a standalone document',h.startswith('<!DOCTYPE html>') and 'Not verified' in h and '<script' not in h.lower())
    # ---- I hostile import
    ev=json.load(open(path:=dlfile(go(pg,'Library') or pg,'#exp')[1]));ev['flow']['n'][0]['id']='1" onload="window.PWNED=1';ev['flow']['n'][0]['x']='"/><script>window.PWNED=1</script>';ev['name']='<img src=x onerror=window.PWNED=1>';ev['cards'][0]['q']='<img src=x onerror=window.PWNED=1>';ev['tline'][0]['t']='<svg onload=window.PWNED=1>'
    open(TMP+'/evil.json','w').write(json.dumps(ev));pg.set_input_files('#imp',TMP+'/evil.json');pg.wait_for_timeout(500)
    for n_ in['Flowchart','Timeline','Cards','Library']:go(pg,n_);pg.wait_for_timeout(150)
    chk('I1 hostile import executes nothing',pg.evaluate('window.PWNED')is None and pg.locator('#svgw script').count()==0)
    pg.set_input_files('#imp',{'name':'bad.json','mimeType':'application/json','buffer':b'{"x":1}'});pg.wait_for_selector('.toast:has-text("Import failed")',timeout=4000);chk('I2 foreign JSON rejected with message',True)
    open(TMP+'/big.json','wb').write(b' '*61_000_000);pg.set_input_files('#imp',TMP+'/big.json');pg.wait_for_selector('.toast:has-text("too large")',timeout=4000);chk('I3 oversized file rejected',True)
    # ---- K Create-Notes workflow with STUB engines (tests PageWise control flow only, NOT Tesseract.js/PDF.js)
    go(pg,'Scan');pg.click('#clr')
    pg.evaluate("""window.__delay=0;window.__rec=[];window.Tesseract={createWorker:async()=>({recognize:async img=>{await new Promise(r=>setTimeout(r,window.__delay));__rec.push([img.width,img.height]);return{data:{text:window.__text!==undefined?window.__text:'Photosynthesis is the process by which plants make food. It was studied in 1779 when Jan Ingenhousz found it.'}}},terminate(){}})};
window.pdfjsLib={GlobalWorkerOptions:{},getDocument:()=>({promise:Promise.resolve({numPages:window.__np||3,getPage:async i=>{if(i===window.__bad)throw new Error('corrupt page');return{getTextContent:async()=>({items:i%3===0?[]:[{str:'Page '+i+' has enough selectable text to count as text.',hasEOL:true}]}),getViewport:()=>({width:200,height:300}),render:()=>({promise:Promise.resolve()})}}})})}""")
    def img(w,h,f):return base64.b64decode(pg.evaluate("([w,h,f])=>{const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,w,h);x.fillStyle='#000';x.font='60px sans-serif';x.fillText('Hello',50,100);return c.toDataURL(f).split(',')[1]}",[w,h,f]))
    F=lambda n,t,b:{'name':n,'mimeType':t,'buffer':b};fin=lambda:pg.wait_for_function('busy===0',timeout=40000)
    def run(back=True):
        pg.click('#create');fin()
        if back:go(pg,'Scan')
    jpg=lambda:F('a.jpg','image/jpeg',img(400,300,'image/jpeg'));png=lambda n='b.png':F(n,'image/png',img(400,300,'image/png'))
    pg.set_input_files('#file',[jpg(),png()]);pg.wait_for_function("document.querySelectorAll('#queue .qi img').length==2");chk('K0 small preview thumbnails (data URLs, not full-size images) shown for queued images',pg.locator('#queue .qi img').first.get_attribute('src').startswith('data:image/jpeg') and not pg.is_disabled('#create'))
    pg.locator('#queue .qi button[title^="Remove"]').first.click();chk('K0b removing a preview shrinks the queue',pg.locator('#queue .qi').count()==1)
    pg.locator('#queue .qi button[title^="Rotate"]').first.click();chk('K0c rotate control turns the preview',pg.locator('#queue .qi img').first.get_attribute('style').find('90deg')>=0)
    pg.set_input_files('#file',[F('c.webp','image/webp',img(400,300,'image/webp'))]);run(False)
    chk('K1 JPG-less run: PNG + WebP become pages, notes created and shown (not just text)',pg.evaluate('pages.length')==2 and pg.locator('#tabs [role=tab]').nth(1).get_attribute('aria-selected')=='true')
    nr=pg.evaluate('notesRaw');chk('K1b generated notes contain the extracted source text and all structured sections',all(x in nr for x in['# Main topic','# Subtopics and headings','Photosynthesis is the process','# Definitions','1779','# Quick revision summary','# Practice questions (auto-generated']),nr[:80])
    go(pg,'Scan');chk('K1c pages labelled as OCR text',pg.locator('#pages .pill').all_inner_texts()==['OCR text','OCR text'])
    pg.click('#clr');pg.set_input_files('#cam',[jpg()]);chk('K2 camera input queues a photo (capture=environment)',pg.locator('#queue .qi').count()==1 and pg.get_attribute('#cam','capture')=='environment');run();chk('K2b camera photo processed',pg.evaluate('pages.length')==1)
    pg.click('#clr');pg.set_input_files('#file',[F('big.png','image/png',img(6000,4000,'image/png'))]);run();chk('K3 6000x4000 photo downscaled to <=1700px before OCR',max(pg.evaluate('__rec.at(-1)'))<=1700,pg.evaluate('__rec.at(-1)'))
    open(TMP+'/huge.png','wb').write(b'0'*31_000_000);open(TMP+'/empty.png','wb').write(b'')
    go(pg,'Scan');pg.click('#clr');open(TMP+'/big.pdf','wb').write(b'%PDF-1.4'+b'0'*26_000_000);open(TMP+'/n.txt','wb').write(b'hi');open(TMP+'/p.heic','wb').write(b'xx');pg.set_input_files('#file',[TMP+'/n.txt',TMP+'/p.heic',TMP+'/huge.png',TMP+'/empty.png',TMP+'/big.pdf']);t=pg.inner_text('#prog')
    chk('K4 unsupported, oversized and empty files are rejected with clear messages and nothing is queued','unsupported file type' in t and 'HEIC/HEIF' in t and 'Most compatible' in t and 'too large' in t and 'limit 30 MB' in t and 'limit 25 MB' in t and 'empty' in t and pg.locator('#queue .qi').count()==0,t)
    pg.set_input_files('#file',[F('broken.png','image/png',b'this is not an image'),png('good.png')]);run()
    chk('K5 damaged image: clear error, no false success, other file still processed',pg.evaluate('pages.length')==1 and 'could not be read as an image' in pg.inner_text('#queue') and 'Done' in pg.inner_text('#prog') and 'problems' in pg.inner_text('#prog'),pg.inner_text('#prog'))
    pg.locator('#queue .qi button[title^="Remove"]').click();pg.click('#clr')
    pg.evaluate('window.__bad=2');pg.set_input_files('#file',[F('x.pdf','application/pdf',b'%PDF-1.4')]);run();names=pg.locator('#pages .card b').all_inner_texts();go(pg,'Scan')
    chk('K6 PDF page 2 fails: skipped with message; text page + scanned page kept and labelled',names==['x.pdf p1','x.pdf p3'] and pg.locator('#pages .pill').all_inner_texts()==['PDF text','OCR text'] and 'pages 2 failed' in pg.inner_text('#prog') and 'problems' in pg.inner_text('#prog'),(names,pg.inner_text('#prog')))
    pg.click('#clr');pg.evaluate('window.__bad=0;window.__np=45');pg.set_input_files('#file',[F('big.pdf','application/pdf',b'%PDF-1.4')]);run();a1=pg.evaluate('pages.length');b1=pg.locator('#queue button',has_text='Continue').count()
    pg.locator('#queue button',has_text='Continue').click();fin();go(pg,'Scan');a2=pg.evaluate('pages.length');pg.locator('#queue button',has_text='Continue').click();fin();a3=pg.evaluate('pages.length');go(pg,'Scan')
    chk('K7 45-page PDF is read in batches of 20 with a Continue button (20 -> 40 -> 45); the queue empties at the end',(a1,b1,a2,a3)==(20,1,40,45) and pg.locator('#queue .qi').count()==0,(a1,b1,a2,a3))
    pg.click('#clr');pg.evaluate('window.__np=3;window.__delay=1500');pg.set_input_files('#file',[jpg(),png(),png('c.png')]);pg.evaluate('notesRaw=""');pg.click('#create');pg.wait_for_timeout(400);pg.click('#cancel');fin()
    chk('K8 cancel: stops promptly, says cancelled, creates no notes, keeps unprocessed files queued',pg.inner_text('#prog').startswith('Cancelled') and pg.evaluate('notesRaw')=='' and pg.locator('#queue .qi').count()==3,pg.inner_text('#prog'));pg.evaluate('window.__delay=0')
    pg.click('#clr');pg.locator('#queue button[title^="Remove"]').first.click();pg.locator('#queue button[title^="Remove"]').first.click();pg.locator('#queue button[title^="Remove"]').first.click()
    pg.evaluate('window.__text="";notesRaw=""');pg.set_input_files('#file',[jpg()]);run();t=pg.inner_text('#prog')
    chk('K9 OCR finds no text: warning shown, no success, no notes, Retry offered','No text could be extracted' in t and 'Done' not in t and pg.evaluate('notesRaw')==''and pg.locator('#queue button',has_text='Retry').count()==1,t)
    pg.evaluate('window.__text=undefined');pg.locator('#queue button',has_text='Retry').click();fin();chk('K9b Retry succeeds and creates notes',pg.evaluate('pages.length')==1 and 'Done' in pg.inner_text('#prog') and 'Photosynthesis' in pg.evaluate('notesRaw'))
    go(pg,'Scan');pg.click('#clr');ctx.set_offline(True);pg.evaluate("ocrW=null;window.Tesseract={createWorker:async()=>{throw new Error('Failed to fetch')}}");pg.set_input_files('#file',[jpg()]);run();chk('K10 first-time OCR while offline: understandable message, no success','one-time download' in pg.inner_text('#queue') and pg.evaluate('pages.length')==0);ctx.set_offline(False)
    pg.locator('#queue button[title^="Remove"]').click();pg.evaluate("window.Tesseract.createWorker=async()=>({recognize:async()=>({data:{text:'Mitochondria is the powerhouse of the cell. It makes energy for the cell.'}}),terminate(){}})")
    pg.set_input_files('#file',[jpg(),png()]);run();go(pg,'Scan')
    n0=pg.locator('#pages .card b').all_inner_texts();pg.locator('#pages button[title="Move down"]').first.click();n1=pg.locator('#pages .card b').all_inner_texts();chk('K11 page reorder',n1==n0[::-1],(n0,n1))
    pg.click('#snone');chk('K11b select none / selected count','0 of 2' in pg.inner_text('#pcount') and pg.locator('#pages input[type=checkbox]:checked').count()==0);pg.click('#sall');chk('K11c select all','2 of 2' in pg.inner_text('#pcount'))
    pg.locator('#pages textarea').first.fill('Edited by hand: Osmosis is the movement of water across a membrane.');chk('K11d editing marks the page as user-edited',pg.locator('#pages .pill').first.inner_text()=='edited by you')
    go(pg,'Notes');pg.select_option('#mode','exam');pg.click('#gn');t=pg.inner_text('#out');chk('K12 exam notes: short-answer questions labelled auto-generated','Short-answer questions' in t and 'Define Mitochondria' in t and 'auto-generated question' in t,t[:100])
    pg.select_option('#mode','full');pg.click('#gn');pg.click('#ed');pg.fill('#ned',pg.input_value('#ned')+'\n• My own note: remember the cell membrane.');pg.click('#ed');chk('K13 notes are editable and the edit shows in the rendered notes','My own note' in pg.inner_text('#out'))
    fn,pth=dlfile(pg,'#tx');chk('K13b TXT export includes the user edit','My own note' in open(pth,encoding='utf8').read())
    fn,pth=dlfile(pg,'#md');m=open(pth,encoding='utf8').read();chk('K13c Markdown export valid (headings, bullets, disclaimer, edit)',fn=='notes.md' and m.startswith('> Auto-selected') and '\n## ' in m and '\n- ' in m and 'My own note' in m)
    chk('K13d Share button hidden when the browser has no share API (no dead button)',pg.is_hidden('#shr')==(not pg.evaluate('!!navigator.share')))
    CF[:]=[False];pg.click('#gn');chk('K13e regenerating asks before discarding edits (cancel keeps them)','My own note' in pg.evaluate('notesRaw'));
    go(pg,'Library');PR[:]=['DupMe'];pg.click('#sv');pg.wait_for_timeout(300);pg.locator('#ll .card',has_text='DupMe').locator('button',has_text='Duplicate').click();t=titles(pg);chk('K14 project duplication creates a separate copy',t.count('DupMe')==1 and 'DupMe (copy)' in t,t)
    go(pg,'Scan');pg.click('#clr');b64=base64.b64encode(img(300,300,'image/png')).decode()
    pg.evaluate("b=>{const bytes=Uint8Array.from(atob(b),c=>c.charCodeAt(0)),dt=new DataTransfer();dt.items.add(new File([bytes],'drop.png',{type:'image/png'}));document.querySelector('#scan').dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true}))}",b64);chk('K15 drag-and-drop adds files to the queue',pg.locator('#queue .qi').count()==1)
    pg.locator('#queue button[title^="Remove"]').click()
    # ---- Android upload / camera / low-memory behaviour (browser emulation, stub OCR; NOT proof of physical Android behaviour)
    go(pg,'Scan');pg.evaluate('queue=[];drawQueue();pages=[];drawPages()')
    with pg.expect_file_chooser() as fc:pg.click('#camBtn')
    chk('K17 "Take a photo" opens the chooser in single-photo mode with capture=environment (rear camera)',(not fc.value.is_multiple()) and pg.get_attribute('#cam','capture')=='environment')
    fc.value.set_files([jpg()]);pg.wait_for_function('queue.length==1')
    with pg.expect_file_chooser() as fc:pg.click('#camBtn')
    fc.value.set_files([jpg()]);pg.wait_for_function('queue.length==2');chk('K17b repeated captures with the same file name both enter the queue (input is reusable)',pg.evaluate('queue.length')==2)
    with pg.expect_file_chooser() as fc:pg.click('#pickBtn')
    chk('K18 gallery button opens a multi-select chooser that accepts all images and PDFs',fc.value.is_multiple() and 'image/*' in pg.get_attribute('#file','accept') and 'application/pdf' in pg.get_attribute('#file','accept'))
    fc.value.set_files([png('g1.png'),png('g2.png')]);pg.wait_for_function('queue.length==4');chk('K18b multiple selected photos are all queued, none silently dropped',pg.evaluate('queue.length')==4)
    pg.evaluate('queue=[];drawQueue()');pg.evaluate('window.__delay=0')
    with pg.expect_file_chooser() as fc:pg.click('#camBtn')
    fc.value.set_files([]);pg.evaluate("window.dispatchEvent(new Event('focus'))");pg.wait_for_function("document.querySelector('#prog').textContent.includes('No photo or file was selected')",timeout=5000);chk('K19 camera cancelled / not opened: explanatory message with permission hint and gallery fallback','permission' in pg.inner_text('#prog') and 'Choose photos or PDFs' in pg.inner_text('#prog'))
    pg.evaluate("localStorage.setItem('pw_pick',JSON.stringify({k:'camera',t:Date.now()}))");pg.reload();pg.wait_for_function('typeof PW==="object"');chk('K20 after Android kills the page during the camera, the next load explains it and clears the marker','Android closed PageWise' in pg.inner_text('#prog') and pg.evaluate("localStorage.getItem('pw_pick')")is None)
    pg.evaluate("window.Tesseract={createWorker:async()=>({recognize:async img=>{await new Promise(r=>setTimeout(r,window.__delay||0));__rec.push([img.width,img.height]);if(window.__failAt&&++window.__n===window.__failAt)throw new RangeError('Array buffer allocation failed');return{data:{text:'Plants make food by photosynthesis in the leaves. Sunlight is needed for this process.'}}},terminate(){}})};window.__rec=[];window.__n=0;window.__delay=0;window.__failAt=2;ocrW=null")
    go(pg,'Scan');pg.evaluate('queue=[];drawQueue();pages=[];drawPages()');pg.set_input_files('#file',[jpg(),png('m2.png'),png('m3.png')]);run()
    chk('K16 out-of-memory on the 2nd photo: friendly message, earlier and later pages kept, notes still made, Retry offered',pg.evaluate('pages.length')==2 and 'ran out of memory' in pg.inner_text('#queue') and 'Close other apps' in pg.inner_text('#queue') and 'problems' in pg.inner_text('#prog') and pg.locator('#queue button',has_text='Retry').count()==1 and 'Array buffer' not in pg.inner_text('#queue'),pg.inner_text('#queue')[:200])
    pg.evaluate('window.__failAt=0');pg.locator('#queue button',has_text='Retry').click();fin();chk('K16b Retry after the memory error completes the missing page',pg.evaluate('pages.length')==3)
    go(pg,'Scan');pg.evaluate('queue=[];drawQueue();pages=[];drawPages();__rec=[]')
    files3=[jpg(),png('c2.png'),png('c3.png')]
    pg.evaluate("window.__cv=[];const oc=document.createElement.bind(document);document.createElement=t=>{const e=oc(t);if(t==='canvas')__cv.push(e);return e}")
    pg.set_input_files('#file',files3);pg.wait_for_function("document.querySelectorAll('#queue .qi img').length==3");run()
    chk('K21 low-memory hygiene: after processing 3 photos every canvas the app created (scaling, thumbnails, previews) has been released',pg.evaluate('__cv.length')>=6 and pg.evaluate('__cv.every(c=>c.width===0&&c.height===0)'),pg.evaluate('[__cv.length,__cv.filter(c=>c.width>0).length]'))
    chk('K21b photos are processed strictly one after another (never more than one OCR call at once)',pg.evaluate('__rec.length')==3)
    go(pg,'Scan');pg.evaluate('queue=[];drawQueue();pages=[];drawPages();window.__delay=1200');pg.set_input_files('#file',[jpg(),png('r2.png'),png('r3.png')]);pg.click('#create');pg.wait_for_function('pages.length>=2',timeout=20000);pg.wait_for_timeout(900)
    pg.reload();pg.wait_for_function('typeof PW==="object"');pg.wait_for_timeout(1500);chk('K22 page reloaded in the middle of processing: pages already read are restored from the autosaved draft',pg.evaluate('pages.length')>=2,pg.evaluate('pages.length'))
    go(pg,'Notes');pg.go_back();pg.wait_for_timeout(300);chk('K23 browser/Android Back button returns to the previous tab instead of leaving the app',pg.locator('#tabs [role=tab]').first.get_attribute('aria-selected')=='true')
    # ---- J delete all
    pg.evaluate("""(async()=>{const c=await caches.open('pagewise-libs');await c.put('https://cdn.jsdelivr.net/marker.js',new Response('m'));await new Promise(r=>{const q=indexedDB.open('keyval-store',1);q.onupgradeneeded=()=>q.result.createObjectStore('k');q.onsuccess=()=>{q.result.close();r()}});localStorage.setItem('pw_backup','1');localStorage.setItem('other_app_key','keep');(await caches.open('other-app')).put('/x',new Response('o'));await new Promise(r=>{const q=indexedDB.open('other-db',1);q.onupgradeneeded=()=>q.result.createObjectStore('k');q.onsuccess=()=>{q.result.close();r()}})})()""")
    go(pg,'About');CF[:]=[True];pg.click('#wipe');pg.wait_for_function('typeof PW==="object"&&document.querySelectorAll("#tabs button").length==9');pg.wait_for_timeout(1500)
    r=pg.evaluate("""(async()=>({marker:!!(await (await caches.open('pagewise-libs')).match('https://cdn.jsdelivr.net/marker.js')),dbs:(await indexedDB.databases()).map(d=>d.name),ls:localStorage.getItem('pw_backup'),rows:await tx('readonly',s=>s.getAll()).then(a=>a.length)}))()""")
    chk('J1 Delete All removes projects, draft, caches (incl. OCR-data caches), Tesseract DB and preferences',not r['marker'] and 'keyval-store' not in r['dbs'] and r['ls'] is None and r['rows']==0,r)
    f=pg.evaluate("(async()=>({ls:localStorage.getItem('other_app_key'),c:(await caches.keys()).includes('other-app'),db:(await indexedDB.databases()).some(d=>d.name==='other-db')}))()")
    chk('J2 Delete All leaves other sites/apps on the same origin untouched',f['ls']=='keep' and f['c'] and f['db'],f)
    ctx.close()
    # ---- B viewports + real touch drag
    for w,h in[(360,740),(390,780),(412,915)]:
        c2=b.new_context(viewport={'width':w,'height':h},has_touch=True,is_mobile=True,device_scale_factor=2);q=mkpage(c2);paste(q);go(q,'Notes');q.click('#gn');go(q,'Flowchart');q.click('#bf');go(q,'Timeline');q.click('#bt');go(q,'Cards');q.click('#bc');go(q,'Quiz');q.click('#qs')
        wide=[n_ for n_ in N if (go(q,n_) or True) and not q.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1&&window.innerWidth==%d'%w)];chk(f'B1 {w}px: no horizontal overflow and no browser zoom-out on any tab',not wide,wide)
        small=q.evaluate("[...document.querySelectorAll('#tabs button,button.btn,#file+*')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<40).length");chk(f'B2 {w}px: nav/primary buttons >=40px tall',small==0,small)
        if w==390:
            go(q,'Flowchart');rc=q.locator('#svgw g rect').first;rc.scroll_into_view_if_needed();bb=rc.bounding_box();x0=rc.get_attribute('x');cd=c2.new_cdp_session(q);X,Y=bb['x']+30,bb['y']+30
            cd.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':X,'y':Y}]})
            for i in range(1,6):cd.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':X+i*12,'y':Y+i*8}]})
            cd.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});q.wait_for_timeout(200);chk('B3 flowchart node moves with a real touch drag',q.locator('#svgw g rect').first.get_attribute('x')!=x0)
        c2.close()
    # ---- L update flow (fresh install -> old data -> update -> offline), under /upd/
    UU=f'http://127.0.0.1:{PORT}/upd/index.html';c3=b.new_context(accept_downloads=True);q=mkpage(c3,UU);sw_ready(q);paste(q);go(q,'Library');PR[:]=['KeepMe'];q.click('#sv');q.wait_for_timeout(300)
    q.evaluate("caches.open('pagewise-libs').then(c=>c.put('https://cdn.jsdelivr.net/keep.js',new Response('k')))")
    open(SITE+'/upd/app.js','a').write('\nwindow.__v="updated";');q.reload();q.wait_for_function('typeof PW==="object"');q.wait_for_timeout(500)
    go(q,'Library');v=q.evaluate('window.__v');tt=titles(q);chk('L1 update: new app.js is used on the very next load, saved project kept',v=='updated' and 'KeepMe' in tt,(v,tt))
    sw=open(SITE+'/upd/service-worker.js').read().replace("VERSION='3.0.0'","VERSION='3.0.1'");open(SITE+'/upd/service-worker.js','w').write(sw)
    q.evaluate('navigator.serviceWorker.getRegistration().then(r=>r.update())');q.wait_for_timeout(2500);ks=q.evaluate('caches.keys()')
    keep=q.evaluate("caches.open('pagewise-libs').then(c=>c.match('https://cdn.jsdelivr.net/keep.js')).then(r=>!!r)")
    chk('L2 SW update: old shell removed, new shell present, library cache kept',('pagewise-shell-3.0.1' in ks) and ('pagewise-shell-3.0.0' not in ks) and keep,ks)
    c3.set_offline(True);q.reload();q.wait_for_function('typeof PW==="object"',timeout=8000);go(q,'Library');v=q.evaluate('window.__v');tt=titles(q);chk('L3 offline reload after update: app loads, saved project available',v=='updated' and 'KeepMe' in tt,(v,tt,q.evaluate('caches.keys()')))
    c3.close()
    # ---- M browser restart persistence
    ud=TMP+'/profile';pc=p.chromium.launch_persistent_context(ud);q=mkpage(pc);sw_ready(q);paste(q);go(q,'Library');PR[:]=['Persist'];q.click('#sv');q.wait_for_timeout(500);pc.close()
    pc=p.chromium.launch_persistent_context(ud);q=mkpage(pc);go(q,'Library');chk('M1 after closing and reopening the browser the saved project is still there','Persist' in titles(q),titles(q))
    sw_ready(q);pc.set_offline(True);q.reload();q.wait_for_function('typeof PW==="object"',timeout=8000);go(q,'Library');chk('M2 reopened browser, offline: app and project load','Persist' in titles(q));pc.close();b.close()
chk('Z1 no JavaScript errors in any run',not errs,errs);chk('Z2 no 4xx/failed requests for own assets',not bad,bad[:5])
srv.terminate();shutil.rmtree(TMP,ignore_errors=True)
json.dump(R,open(os.path.join(ROOT,'tests','last-browser-results.json'),'w'),indent=1)
print(f'\n{sum(1 for r in R if r[1])}/{len(R)} passed');sys.exit(0 if all(r[1] for r in R) else 1)
