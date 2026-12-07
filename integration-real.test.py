"""PageWise INTEGRATION test with REAL documents and REAL engines where this environment allows:
  * OCR  : native Tesseract 5 (same engine as Tesseract.js, same eng.traineddata) run by a local test adapter behind window.Tesseract.
           This is NOT Tesseract.js: the Tesseract.js wasm worker, its loading and its language-data download are NOT exercised here.
  * PDF  : the real PDF.js from a local npm copy (pdfjs-dist; version differs from the CDN 3.11.174 the app pins) served in place of the CDN files.
Needs: playwright+chromium, Pillow, reportlab, tesseract CLI, /opt/npm-tools/node_modules/pdfjs-dist (override with PDFJS_DIR). Exits 2 (skipped) if unavailable."""
import json,os,re,shutil,subprocess,sys,tempfile,textwrap,threading,time,io,random
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));PJ=os.environ.get('PDFJS_DIR','/opt/npm-tools/node_modules/pdfjs-dist/build')
try:
    from PIL import Image,ImageDraw,ImageFont,ImageFilter;from reportlab.pdfgen import canvas as rl;from playwright.sync_api import sync_playwright
    assert shutil.which('tesseract') and os.path.exists(PJ+'/pdf.mjs')
except Exception as e:print('SKIPPED: prerequisites missing:',e);sys.exit(2)
TMP=tempfile.mkdtemp();SITE=TMP+'/site';shutil.copytree(ROOT,SITE+'/pagewise',ignore=shutil.ignore_patterns('tests','docs'));D=TMP+'/docs';os.makedirs(D)
BIO=["PHOTOSYNTHESIS","","Chlorophyll and Light","Photosynthesis is the process by which green plants make food using sunlight.","Chlorophyll is the green pigment that absorbs light energy.","Stomata are tiny pores on the leaf surface that allow gases to enter and leave.","In 1779 Jan Ingenhousz showed that plants need light to purify air.","Glucose is a simple sugar produced during photosynthesis."]
HIST=["THE REVOLT OF 1857","","Causes and Results","The Revolt of 1857 began at Meerut in 1857.","Sepoy is an Indian soldier who served in the British army.","The Indian National Congress was established in 1885.","Partition of Bengal took place in 1905.","Swadeshi means self reliance and the use of Indian goods."]
KEY={'bio':['photosynthesis','chlorophyll','sunlight','stomata','ingenhousz','1779','glucose'],'hist':['revolt','meerut','1857','sepoy','congress','1885','1905','swadeshi']}
def page(lines,photo=False):
    im=Image.new('L',(1240,1500),255);d=ImageDraw.Draw(im);y=80
    for k,l in enumerate(lines):
        big=k==0;f=ImageFont.truetype('DejaVuSans-Bold.ttf' if big else 'DejaVuSans.ttf',50 if big else 34)
        for w in (textwrap.wrap(l,58) or ['']):d.text((70,y),w,font=f,fill=0);y+=70 if big else 48
        y+=22
    if photo:
        random.seed(1);im=im.rotate(2,expand=True,fillcolor=235).filter(ImageFilter.GaussianBlur(.8));px=im.load()
        for i in range(0,im.width,2):
            for j in range(0,im.height,2):px[i,j]=max(0,min(255,int(px[i,j]*(0.75+0.25*i/im.width))+random.randint(-12,12)))
    return im.convert('RGB')
bio,hist=page(BIO),page(HIST);bio.save(D+'/bio.png');hist.save(D+'/hist.jpg',quality=90);hist.save(D+'/hist.webp');page(BIO,True).save(D+'/bio_photo.jpg',quality=55)
for n,L in(('text3',[BIO,HIST,BIO]),):
    c=rl.Canvas(D+'/text3.pdf')
    for Ls in L:
        y=800
        for l in Ls:c.setFont('Helvetica-Bold' if l.isupper() else 'Helvetica',16);c.drawString(60,y,l);y-=34
        c.showPage()
    c.save()
bio.save(D+'/scan2.pdf','PDF',save_all=True,append_images=[hist],resolution=150)
c=rl.Canvas(D+'/big60.pdf')
for i in range(60):c.setFont('Helvetica',14);c.drawString(60,800,f'Page number {i+1} of the long document discusses topic {i+1} in some detail today.');c.showPage()
c.save();open(D+'/corrupt.pdf','wb').write(open(D+'/scan2.pdf','rb').read()[:900]);open(D+'/garbage.png','wb').write(b'not an image at all')
class H(SimpleHTTPRequestHandler):
    calls=0
    def __init__(s,*a,**k):super().__init__(*a,directory=SITE,**k)
    def log_message(s,*a):pass
    def do_GET(s):
        if s.path.startswith('/__pdfjs/'):
            b=open(PJ+'/'+s.path[9:],'rb').read();s.send_response(200);s.send_header('Content-Type','text/javascript');s.send_header('Access-Control-Allow-Origin','*');s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b);return
        if s.path=='/__count':b=str(H.calls).encode();s.send_response(200);s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b);return
        super().do_GET()
    def do_POST(s):
        H.calls+=1;data=s.rfile.read(int(s.headers['Content-Length']));f=tempfile.mktemp(suffix='.png',dir=TMP);open(f,'wb').write(data)
        out=subprocess.run(['tesseract',f,'stdout','-l','eng','--psm','3'],capture_output=True,text=True).stdout.encode();s.send_response(200);s.send_header('Content-Length',str(len(out)));s.end_headers();s.wfile.write(out)
srv=ThreadingHTTPServer(('127.0.0.1',0),H);PORT=srv.server_address[1];threading.Thread(target=srv.serve_forever,daemon=True).start()
R=[]
def chk(n,c,d=''):R.append((n,bool(c),str(d)[:200]));print('PASS' if c else 'FAIL',n,('| '+str(d)[:200]) if not c else '')
norm=lambda t:re.sub(r'[^a-z0-9 ]','',t.lower())
def cover(text,keys):t=norm(text);return sum(k in t for k in keys)/len(keys)
CF=[]
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(viewport={'width':390,'height':780},has_touch=True,is_mobile=True,accept_downloads=True,service_workers='block')
    ctx.route('**/tesseract.min.js',lambda r:r.abort())
    ctx.route('**/pdf.min.js',lambda r:r.fulfill(status=200,content_type='text/javascript',body=f"import('http://127.0.0.1:{PORT}/__pdfjs/pdf.mjs').then(m=>{{window.pdfjsLib=m}})"))
    ctx.route('**/pdf.worker.min.js',lambda r:r.fulfill(status=200,content_type='text/javascript',headers={'Access-Control-Allow-Origin':'*'},body=open(PJ+'/pdf.worker.mjs').read()))
    ctx.add_init_script("window.Tesseract={createWorker:async()=>({recognize:async img=>{const b=img instanceof Blob?img:await new Promise(r=>img.toBlob(r,'image/png'));const r=await fetch('/__ocr',{method:'POST',body:b});return{data:{text:await r.text()}}},terminate(){}})};")
    pg=ctx.new_page();pg.set_default_timeout(60000);pg.on('dialog',lambda d:d.accept('Workflow') if d.type=='prompt' else d.accept() if d.type!='confirm' else (d.accept() if (CF.pop(0) if CF else True) else d.dismiss()));errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(f'http://127.0.0.1:{PORT}/pagewise/index.html?autosetup=0');pg.wait_for_function('typeof PW==="object"&&typeof pdfjsLib!=="undefined"')
    go=lambda n:pg.locator('#tabs [role=tab]').nth(['Scan','Notes','Extract','Flowchart','Timeline','Cards','Quiz','Library','About'].index(n)).click()
    def clr():go('Scan');pg.click('#clr');pg.evaluate('notesRaw="";queue.forEach(x=>x.url&&URL.revokeObjectURL(x.url));queue=[];drawQueue()')
    def work(files,timeout=240000):
        t=time.time();pg.set_input_files('#file',[D+'/'+f for f in files]);pg.click('#create');pg.wait_for_function('busy===0',timeout=timeout);return time.time()-t
    pgs=lambda:pg.evaluate('pages.map(p=>({n:p.name,t:p.text,s:p.src,on:p.on}))')
    # 1 single photo-like page images, formats
    for f,k in[('bio.png','bio'),('hist.jpg','hist'),('hist.webp','hist'),('bio_photo.jpg','bio')]:
        clr();work([f]);P=pgs();cv=cover(P[0]['t'],KEY[k]) if P else 0;chk(f'R1 real OCR of {f}: >=80% of key terms recovered, labelled OCR',len(P)==1 and cv>=.8 and P[0]['s']=='ocr',(round(cv,2),P[0]['t'][:80] if P else pg.inner_text('#prog')))
    clr();work(['bio.png']);nr=pg.evaluate('notesRaw');chk('R2 notes generated from the real OCR text contain source sentences and every structured section',all(x in nr for x in['# Main topic','# Subtopics and headings','# Definitions','# Important dates and events','# Quick revision summary','# Practice questions'])and 'ingenhousz' in nr.lower() and 'chlorophyll' in nr.lower(),nr[:120])
    clr();work(['hist.jpg','hist.webp','bio_photo.jpg']);P=pgs();chk('R3 multiple images in one run: 3 pages, notes created',len(P)==3 and pg.evaluate('notesRaw').startswith('\n# Main topic'),[x['n'] for x in P])
    # 2 PDFs
    c0=int(pg.evaluate("fetch('/__count').then(r=>r.text())"));clr();work(['text3.pdf']);P=pgs();c1=int(pg.evaluate("fetch('/__count').then(r=>r.text())"))
    chk('R4 digital 3-page PDF: text extracted by real PDF.js, labelled PDF text, no OCR used',len(P)==3 and all(x['s']=='pdf-text' for x in P) and c1==c0 and cover(P[0]['t'],KEY['bio'])>=.8 and cover(P[1]['t'],KEY['hist'])>=.8,([x['s'] for x in P],c1-c0,[round(cover(x['t'],KEY['bio']),2) for x in P]))
    clr();work(['scan2.pdf']);P=pgs();chk('R5 scanned 2-page PDF: rendered by real PDF.js, OCR applied, labelled OCR',len(P)==2 and all(x['s']=='ocr' for x in P) and cover(P[0]['t'],KEY['bio'])>=.8 and cover(P[1]['t'],KEY['hist'])>=.8,([x['s'] for x in P],pg.inner_text('#prog')))
    clr();work(['text3.pdf','scan2.pdf','bio.png']);P=pgs();chk('R6 mixed upload (digital PDF + scanned PDF + photo): 6 pages in order with correct source labels',[x['s'] for x in P]==['pdf-text']*3+['ocr']*3,[x['s'] for x in P])
    clr();el=work(['big60.pdf']);P=pgs();chk('R7 60-page PDF: first batch of 20 pages read page by page, Continue offered',len(P)==20 and 'page number 20' in norm(P[-1]['t']) and pg.locator('#queue button',has_text='Continue').count()==1,(len(P),round(el,1)))
    go('Scan');pg.locator('#queue button',has_text='Continue').click();pg.wait_for_function('busy===0',timeout=240000);chk('R7b Continue reads the next 20 pages (40 in total, in order)',len(pgs())==40 and 'page number 40' in norm(pgs()[-1]['t']))
    clr();work(['corrupt.pdf','garbage.png']);q=pg.inner_text('#queue');chk('R8 corrupt PDF and garbage image: clear errors, no success message, nothing invented',pg.evaluate('pages.length')==0 and 'Done' not in pg.inner_text('#prog') and ('PDF' in q) and 'could not be read as an image' in q and pg.evaluate('notesRaw')=='',q[:200])
    pg.evaluate('queue=[];drawQueue()')
    # 3 realistic student workflow
    clr();work(['scan2.pdf']);go('Scan');pg.locator('#pages input[type=checkbox]').nth(1).uncheck();go('Notes');pg.select_option('#mode','full');pg.click('#gn');nr=pg.evaluate('notesRaw')
    chk('S1 page selection: unselected page is excluded from notes, selected page is included','ingenhousz' in nr.lower() and 'swadeshi' not in nr.lower(),pg.inner_text('#pcount') if False else '')
    go('Scan');pg.locator('#pages input[type=checkbox]').nth(1).check();go('Notes');pg.click('#gn');
    go('Scan');ta=pg.locator('#pages textarea').first;ta.fill(ta.input_value()+'\nMitochondria is the organelle that releases energy in the cell.');chk('S2 user edit is labelled and kept apart from OCR text',pg.locator('#pages .pill').first.inner_text()=='edited by you' and pg.locator('#pages .pill').nth(1).inner_text()=='OCR text')
    go('Notes');pg.select_option('#mode','full');pg.click('#gn');go('Cards');pg.click('#bc');n=pg.evaluate('cards.length');chk('S3 flashcards generated from the document',n>=6,n);pg.click('#cd .fc');chk('S3b card flips to the source sentence',pg.evaluate('cards[ci].a.length')>10)
    go('Quiz');pg.click('#qs');Q=pg.evaluate('Q');chk('S4 quiz generated',len(Q)>=6,len(Q))
    for q in Q:
        if 'm' in q:
            sel=pg.locator('#qz select')
            for i in range(sel.count()):sel.nth(i).select_option(label=q['m'][i]['r'])
            pg.locator('#qz button',has_text='Check').click()
        else:pg.locator('#qz .opt').filter(has_text=re.compile('^'+re.escape(q['a'])+'$')).click()
        pg.locator('#qz button',has_text='Next').click()
    chk('S5 quiz scored 100% when all answers are correct',f'Score: {len(Q)}/{len(Q)}' in pg.inner_text('#qz'),pg.inner_text('#qz')[:30])
    go('Library');pg.click('#sv');pg.wait_for_timeout(500);snap=pg.evaluate('(()=>{const s=JSON.parse(JSON.stringify(snap()));s.pages.forEach(p=>delete p.th);return s})()')
    pg.wait_for_timeout(4500);pg.reload();pg.wait_for_function('typeof PW==="object"');pg.wait_for_timeout(1200);go('Library');pg.wait_for_selector('#ll .card b');t=pg.locator('#ll .card b').all_inner_texts();chk('S6 after refresh the saved project is listed',len(t)==1,t)
    pg.locator('#ll .card button',has_text='Open').first.click();pg.wait_for_timeout(500);snap2=pg.evaluate('(()=>{const s=JSON.parse(JSON.stringify(snap()));s.pages.forEach(p=>delete p.th);return s})()')
    for t_ in snap['tline']:t_.setdefault('star',False)
    chk('S7 reopened project restores pages (with source labels), notes, cards and quiz result exactly',snap2['pages']==snap['pages'] and snap2['notes']==snap['notes'] and snap2['cards']==snap['cards'] and snap2['quiz']==snap['quiz'],[k for k in snap if snap[k]!=snap2.get(k)])
    chk('S8 no JavaScript errors during real-document runs',not errs,errs)
    b.close()
srv.shutdown();json.dump(R,open(ROOT+'/tests/last-integration-results.json','w'),indent=1);print(f'\n{sum(1 for r in R if r[1])}/{len(R)} passed');shutil.rmtree(TMP,ignore_errors=True);sys.exit(0 if all(r[1] for r in R) else 1)
