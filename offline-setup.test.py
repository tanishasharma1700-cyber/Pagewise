"""Offline-setup test with the NETWORK PHYSICALLY DISABLED after setup (servers shut down / sockets refused).
MOCK CDN: a local HTTPS server answers for cdn.jsdelivr.net and cdnjs.cloudflare.com (Chromium --host-resolver-rules) with FAKE assets
(padded files + small Tesseract.js/PDF.js stand-ins that fetch worker, core and language data from inside a Web Worker like the real libraries do).
OCR itself is native Tesseract behind a local adapter. Therefore this verifies PageWise's download, caching, verification, retry, storage-check and offline logic and the
service worker's handling of cross-origin worker requests. It does NOT verify the real CDN URLs, real Tesseract.js file names or real file sizes."""
import json,os,shutil,socket,ssl,subprocess,sys,tempfile,threading,time
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler,BaseHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));TMP=tempfile.mkdtemp();SITE=TMP+'/site';shutil.copytree(ROOT,SITE+'/pagewise',ignore=shutil.ignore_patterns('tests','docs'))
if not shutil.which('openssl') or not shutil.which('tesseract'):print('SKIPPED: openssl/tesseract missing');sys.exit(2)
subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',TMP+'/k.pem','-out',TMP+'/c.pem','-days','2','-subj','/CN=mock','-addext','subjectAltName=DNS:cdn.jsdelivr.net,DNS:cdnjs.cloudflare.com'],capture_output=True,check=True)
from PIL import Image,ImageDraw,ImageFont
im=Image.new('RGB',(900,300),'white');d=ImageDraw.Draw(im);f=ImageFont.truetype('DejaVuSans.ttf',34)
for i,l in enumerate(['PHOTOSYNTHESIS','Photosynthesis is the process by which plants make food.','Chlorophyll is the green pigment in leaves.']):d.text((30,30+i*80),l,font=f,fill='black')
im.save(TMP+'/p.png');FAIL=set();TRUNC=set();LOG=[];AL=[]
def port():s=socket.socket();s.bind(('127.0.0.1',0));p=s.getsockname()[1];s.close();return p
APORT,CPORT,OPORT=port(),port(),port()
class App(SimpleHTTPRequestHandler):
    def __init__(s,*a,**k):super().__init__(*a,directory=SITE,**k)
    def log_message(s,*a):pass
class Ocr(BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def _c(s,n=0):s.send_response(200);s.send_header('Access-Control-Allow-Origin','*');s.send_header('Access-Control-Allow-Headers','*');s.send_header('Content-Length',str(n));s.end_headers()
    def do_OPTIONS(s):s._c()
    def do_POST(s):
        AL.append(1);data=s.rfile.read(int(s.headers['Content-Length']));f=tempfile.mktemp(suffix='.png',dir=TMP);open(f,'wb').write(data)
        o=subprocess.run(['tesseract',f,'stdout','-l','eng','--psm','3'],capture_output=True,text=True).stdout.encode();s._c(len(o));s.wfile.write(o)
SHIM_T="""window.Tesseract={createWorker:async(l,o,opts)=>{opts=opts||{};const code=`self.onmessage=async()=>{try{importScripts('https://cdn.jsdelivr.net/npm/tesseract.js@v5.1.1/dist/worker.min.js','https://cdn.jsdelivr.net/npm/tesseract.js-core@v5.1.0/tesseract-core-simd-lstm.wasm.js');const r=await fetch('https://cdn.jsdelivr.net/npm/@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz');if(!r.ok)throw new Error('HTTP '+r.status);const b=await r.arrayBuffer();postMessage({ok:true,n:b.byteLength})}catch(e){postMessage({ok:false,err:String(e)})}}`;
const w=new Worker(URL.createObjectURL(new Blob([code])));const res=await new Promise(r=>{w.onmessage=e=>r(e.data);w.postMessage(1)});w.terminate();if(!res.ok)throw new Error('OCR data download failed: '+res.err);if(opts.logger)opts.logger({status:'loaded',progress:1});
return{recognize:async img=>{const b=img instanceof Blob?img:await new Promise(r=>img.toBlob(r,'image/png'));const r=await fetch('http://127.0.0.1:%d/__ocr',{method:'POST',body:b});return{data:{text:await r.text()}}},terminate:async()=>{}}}};"""%OPORT
SHIM_P="""window.pdfjsLib={GlobalWorkerOptions:{},getDocument:o=>({promise:(async()=>{const w=new Worker(URL.createObjectURL(new Blob(['importScripts("https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js");postMessage(1)'])));await new Promise((r,j)=>{w.onmessage=r;w.onerror=()=>j(new Error('pdf worker failed'))});w.terminate();const t=new TextDecoder().decode(o.data);return{numPages:1,getPage:async()=>({getTextContent:async()=>({items:[{str:t.includes('PageWise')?'PageWise setup check':'?'}]})}),destroy(){}}})()})};"""
pad=lambda s,n:(s+'\n/*'+'x'*max(0,n-len(s))+'*/').encode()
class Cdn(BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def do_GET(s):
        LOG.append(('GET',s.path))
        if any(k in s.path for k in FAIL):s.send_response(500);s.send_header('Content-Length','0');s.end_headers();return
        p=s.path
        if any(k in p for k in TRUNC):b=b'<html>error page</html>';t='text/html'
        elif p.endswith('tesseract.min.js'):b=pad(SHIM_T,30000);t='text/javascript'
        elif p.endswith('pdf.min.js'):b=pad(SHIM_P,150000);t='text/javascript'
        elif p.endswith('pdf.worker.min.js'):b=pad('/*pdf worker*/',150000);t='text/javascript'
        elif p.endswith('worker.min.js'):b=pad('/*worker*/',4000);t='text/javascript'
        elif p.endswith('tesseract-core-simd-lstm.wasm.js') or p.endswith('tesseract-core-lstm.wasm.js'):b=pad('/*core*/',700000);t='text/javascript'
        elif p.endswith('eng.traineddata.gz'):b=os.urandom(1300000);t='application/gzip'
        else:s.send_response(404);s.send_header('Content-Length','0');s.send_header('Access-Control-Allow-Origin','*');s.end_headers();return
        s.send_response(200);s.send_header('Content-Type',t);s.send_header('Access-Control-Allow-Origin','*');s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
    def do_POST(s):LOG.append(('POST',s.path));s.send_response(405);s.send_header('Content-Length','0');s.end_headers()
def start(h,p,tls=False):
    sv=ThreadingHTTPServer(('127.0.0.1',p),h);sv.daemon_threads=True
    if tls:c=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);c.load_cert_chain(TMP+'/c.pem',TMP+'/k.pem');sv.socket=c.wrap_socket(sv.socket,server_side=True)
    threading.Thread(target=sv.serve_forever,daemon=True).start();return sv
app,cdn,ocr=start(App,APORT),start(Cdn,CPORT,True),start(Ocr,OPORT)
def stop(sv):sv.shutdown();sv.server_close()
APP=f'http://127.0.0.1:{APORT}/pagewise/index.html';R=[]
def chk(n,c,d=''):R.append((n,bool(c),str(d)[:220]));print('PASS' if c else 'FAIL',n,('| '+str(d)[:220]) if not c else '')
ARGS=['--ignore-certificate-errors','--host-resolver-rules='+','.join(f'MAP {h} 127.0.0.1:{CPORT}' for h in['cdn.jsdelivr.net','cdnjs.cloudflare.com'])]
rdy=lambda pg:pg.inner_text('#rdy');ticks=lambda pg:pg.inner_text('#offl').count('✅')
def wait(pg,txt,t=60000):
    try:pg.wait_for_function("t=>document.querySelector('#rdy').textContent.includes(t)",arg=txt,timeout=t)
    except Exception:print('STATE',repr(pg.inner_text('#rdy')),repr(pg.inner_text('#offl')),repr(pg.inner_text('#setupstep')),LOG[-6:]);raise
def load(ctx):
    pg=ctx.new_page();pg.set_default_timeout(30000);pg.on('dialog',lambda d:d.accept());pg.goto(APP);pg.wait_for_function('typeof PW==="object"');return pg
def ocr_notes(pg):
    pg.locator('#tabs [role=tab]').first.click();pg.set_input_files('#file',TMP+'/p.png');pg.click('#create');pg.wait_for_function('busy===0',timeout=60000);return pg.evaluate('notesRaw'),pg.inner_text('#prog')
with sync_playwright() as p:
    b=p.chromium.launch(args=ARGS)
    # S1 first visit
    ctx=b.new_context(accept_downloads=True);pg=load(ctx);s0=rdy(pg);chk('S1a before any download the status is NOT "Offline ready"','Offline ready' not in s0,s0)
    wait(pg,'Offline ready');chk('S1b Offline ready appears only after all 8 checks are verified',ticks(pg)==8 and '⬜' not in pg.inner_text('#offl'),pg.inner_text('#offl'))
    urls=pg.evaluate("(async()=>{const o=[];for(const k of await caches.keys())for(const r of await (await caches.open(k)).keys())o.push(r.url);return o})()")
    chk('S1c worker, WASM core, language data and PDF assets really are in Cache Storage (incl. engine variant prefetch)',all(any(x in u for u in urls) for x in['dist/worker.min.js','tesseract-core-simd-lstm.wasm.js','eng.traineddata.gz','pdf.min.js','pdf.worker.min.js','tesseract-core-lstm.wasm.js']),[u[-40:] for u in urls])
    notes,prog=ocr_notes(pg);chk('S1d photo -> real OCR -> notes works online after setup','photosynthesis' in notes.lower() and 'Done' in prog,prog)
    chk('S1e privacy: third-party host only received GET requests for the asset files; the photo went only to the local OCR adapter',all(m=='GET' and '?' not in q for m,q in LOG) and len(AL)>=2,(LOG[:3],len(AL)))
    ctx.set_offline(True);pg.wait_for_function("document.querySelector('#net').textContent==='Offline'");chk('S5 indicator shows Offline while status stays Offline ready ✓',rdy(pg)=='Offline ready ✓');ctx.set_offline(False)
    pg.locator('#tabs [role=tab]').first.click();pg.evaluate("caches.delete('pagewise-libs')");pg.click('#prep');pg.wait_for_function("document.querySelector('#rdy').textContent.includes('Setting up')||document.querySelector('#rdy').textContent.includes('Offline ready')",timeout=20000);wait(pg,'Offline ready');chk('S7 eviction of the library cache is detected and Retry/Check again restores readiness',ticks(pg)==8)
    pg.evaluate("caches.delete('pagewise-libs')");pg.evaluate('cstat()');pg.wait_for_function("document.querySelector('#rdy').textContent.includes('Not offline-ready')");chk('S7b after eviction the status drops to Not offline-ready (never a stale "ready")',ticks(pg)<8);ctx.close()
    # S2 failure + retry
    FAIL.add('eng.traineddata');ctx=b.new_context();pg=load(ctx);wait(pg,'Setup incomplete');chk('S2a download failure: "Setup incomplete", missing item named, Retry button shown, never Offline ready','Retry downloads' in pg.inner_text('#prep') and '⬜ English language data' in pg.inner_text('#offl') and 'Offline ready' not in rdy(pg) and 'Setup incomplete' in pg.inner_text('#offl'),pg.inner_text('#offl')[:300])
    FAIL.clear();pg.click('#prep');wait(pg,'Offline ready');chk('S2b Retry downloads completes the setup',ticks(pg)==8);ctx.close()
    # S3 truncated / error page cached as 200
    TRUNC.add('eng.traineddata');ctx=b.new_context();pg=load(ctx);wait(pg,'Setup incomplete');chk('S3a truncated language file (HTTP 200 error page) is detected by size verification',ticks(pg)<8 and 'English language data' in pg.inner_text('#offl') and 'Offline ready' not in rdy(pg),pg.inner_text('#offl')[:300])
    TRUNC.clear();pg.click('#prep');wait(pg,'Offline ready');chk('S3b Retry purges the bad cached file and downloads a good one',ticks(pg)==8);ctx.close()
    # S6 insufficient storage
    LOG.clear();ctx=b.new_context();ctx.add_init_script("navigator.storage.estimate=async()=>({quota:50e6,usage:10e6})");pg=load(ctx);wait(pg,'Setup incomplete')
    chk('S6a insufficient storage: clear explanation, recovery button, Retry, not ready','Not enough free storage' in pg.inner_text('#offl') and pg.is_visible('#stohelp') and 'Retry downloads' in pg.inner_text('#prep') and 'Offline ready' not in rdy(pg),pg.inner_text('#offl')[:200])
    chk('S6b no large download was started',not any('traineddata' in q or 'core' in q for _,q in LOG),LOG);pg.click('#stohelp');chk('S6c "Manage storage" opens the Library',pg.locator('#tabs [role=tab]').nth(7).get_attribute('aria-selected')=='true');ctx.close()
    # S4 persistent profile: setup, close browser, kill network, reopen
    prof=TMP+'/profile';pc=p.chromium.launch_persistent_context(prof,args=ARGS,accept_downloads=True);pg=load(pc);wait(pg,'Offline ready');pc.close()
    stop(app);stop(cdn);down=[]
    for pt in(APORT,CPORT):
        try:socket.create_connection(('127.0.0.1',pt),timeout=2).close();down.append(False)
        except OSError:down.append(True)
    chk('S4a the app server and the CDN are really shut down (connections refused)',all(down),down)
    pc=p.chromium.launch_persistent_context(prof,args=ARGS,accept_downloads=True);pg=pc.new_page();pg.set_default_timeout(30000);pg.goto(APP);pg.wait_for_function('typeof PW==="object"',timeout=20000)
    wait(pg,'Offline ready',20000);chk('S4b browser restarted with no network: app loads from cache and still says Offline ready ✓',pg.title()=='PageWise' and rdy(pg)=='Offline ready ✓')
    chk('S4c CDN and app hosts are unreachable from the page',pg.evaluate("fetch('https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/other.js').then(()=>'reachable',()=>'unreachable')")=='unreachable')
    pg.on('dialog',lambda d:d.accept('Offline notes') if d.type=='prompt' else d.accept());notes,prog=ocr_notes(pg);chk('S4d OFFLINE: photo -> OCR -> structured notes with the network disabled','photosynthesis' in notes.lower() and 'Chlorophyll' in notes and '# Main topic' in notes and 'Done' in prog,prog)
    pg.locator('#tabs [role=tab]').nth(7).click();pg.click('#sv');pg.wait_for_timeout(600);chk('S4e OFFLINE: notes saved locally and listed in the Library',pg.locator('#ll .card').count()>=1);pc.close();b.close()
srv=None;json.dump(R,open(ROOT+'/tests/last-offline-results.json','w'),indent=1);print(f'\n{sum(1 for r in R if r[1])}/{len(R)} passed');shutil.rmtree(TMP,ignore_errors=True);sys.exit(0 if all(r[1] for r in R) else 1)
