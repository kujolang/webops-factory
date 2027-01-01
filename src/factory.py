#!/usr/bin/env python3
"""Local WebOps run controller. Workers propose data; trusted code applies bounded edits."""
import argparse, functools, hashlib, heapq, json, os, re, shutil, stat, subprocess, sys, threading, time, uuid
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
from process import bounded
from siteops import write,read,sha,fingerprint,confined,intake,audit,apply
RUN_ID=re.compile(r"[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}")
ROOT=Path(__file__).resolve().parents[1];RUNTIME=ROOT/'.runtime';DEPS=RUNTIME/'deps';RUNS=RUNTIME/'runs';KUJO=DEPS/'kujo/target/release/kujo'
CSP="default-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; script-src 'none'; connect-src 'none'; frame-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'"
SCHEMA={'type':'object','additionalProperties':False,'required':['edits'],'properties':{'edits':{'type':'array','items':{'type':'object','additionalProperties':False,'required':['findingId','value','reason'],'properties':{k:{'type':'string'} for k in ['findingId','value','reason']}}}}}
REVIEW={'type':'object','additionalProperties':False,'required':['verdict','findings'],'properties':{'verdict':{'type':'string','enum':['pass','revise']},'findings':{'type':'array','items':{'type':'string'}}}}

class LocalFiles(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

    def local_path(self):
        port=self.server.server_port
        hosts={'127.0.0.1','localhost',f'127.0.0.1:{port}',f'localhost:{port}'}
        presented=self.headers.get_all('Host',[])
        if len(presented)!=1 or presented[0].lower() not in hosts:
            self.send_error(421)
            return None
        try:return unquote(urlsplit(self.path).path)
        except ValueError:self.send_error(400);return None

    def file_response(self,path,policy=None):
        try:
            fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        except OSError:
            self.send_error(404)
            return
        with os.fdopen(fd,'rb') as file:
            info=os.fstat(file.fileno())
            if not stat.S_ISREG(info.st_mode):
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type',self.guess_type(str(path)))
            self.send_header('Content-Length',str(info.st_size))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            if policy:self.send_header('Content-Security-Policy',policy)
            self.end_headers()
            if self.command!='HEAD':
                remaining=info.st_size
                try:
                    while remaining:
                        chunk=file.read(min(65536,remaining))
                        if not chunk:break
                        self.wfile.write(chunk)
                        remaining-=len(chunk)
                except (BrokenPipeError,ConnectionResetError):pass

    def do_HEAD(self):self.do_GET()


class Preview(LocalFiles):
    def do_GET(self):
        request_path=self.local_path()
        if request_path is None:return
        name=request_path.lstrip('/') or 'index.html'
        try:
            path=confined(Path(self.directory),name)
            if path.is_dir():path=confined(Path(self.directory),name+'/index.html')
        except (ValueError,OSError):
            self.send_error(404)
            return
        self.file_response(path,CSP)

class Server:
    def __init__(self,root):self.server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Preview,directory=str(root)))
    def __enter__(self):
        # The default half-second shutdown poll dominates short preview sessions.
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       kwargs={'poll_interval': 0.05}, daemon=True)
        self.thread.start()
        return 'http://127.0.0.1:'+str(self.server.server_port)

    def __exit__(self,*args):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()

def command(args,cwd,log,timeout=180):
    started=time.monotonic();p=bounded(args,cwd=cwd,env={k:os.environ[k] for k in ('HOME','PATH','TMPDIR','LANG','PLAYWRIGHT_BROWSERS_PATH') if k in os.environ}|{'KUJO_BIN':str(KUJO)},timeout=timeout)
    write(log,{'command':[str(x) for x in args],'exitCode':p.returncode,'durationSeconds':round(time.monotonic()-started,3),'stdout':p.stdout[-60000:],'stderr':p.stderr[-12000:]})
    return p

def crawl_evidence(url,out,checkpoint):
    if checkpoint:checkpoint()
    p=command([DEPS/'siteprobe/siteprobe','crawl',url,'--out',out/'siteprobe','--allow-private-network','--max-pages','30','--max-depth','3','--max-output-bytes','10485760','--json'],DEPS/'siteprobe',out/'siteprobe-command.json')
    if p.returncode:raise ValueError('SiteProbe failed; inspect evidence receipt')
    if checkpoint:checkpoint()
    p=command([DEPS/'siteprobe/siteprobe','verify',out/'siteprobe'],DEPS/'siteprobe',out/'siteprobe-verify.json')
    if p.returncode:raise ValueError('SiteProbe artifact verification failed')

def lens_check(url,folder,receipt):
    return command([DEPS/'lens/lens','check',url,'--out',folder,'--check-links','--accessibility','--fail-on','error','--json'],DEPS/'lens',receipt,240)

def evidence(run,site,label,checkpoint=None):
    out=run/'evidence'/label;out.mkdir(parents=True)
    with Server(site) as url:
        crawl_evidence(url,out,checkpoint)
        if checkpoint:checkpoint()
        p=lens_check(url,out/'lens',out/'lens-command.json')
        if p.returncode not in (0,1) or not (out/'lens/lens-report.json').exists():raise ValueError('Lens browser check failed; inspect evidence receipt')
    return {'siteprobe':'evidence/'+label+'/siteprobe','lens':'evidence/'+label+'/lens','lensExitCode':p.returncode}

def propose(run,key,role,task,data,schema,fixture=False):
    request={'role':role,'task':task,'data':data,'schema':schema};write(run/'requests'/f'{key}.json',request)
    encoded=json.dumps(request)
    if len(encoded.encode())>150000:raise ValueError('Worker context exceeds 150 KB limit')
    if fixture:
        if schema==REVIEW:proposal={'verdict':'pass','findings':[]}
        else:
            values=read(run/'mission.json').get('fixtureValues',{});proposal={'edits':[{'findingId':f['id'],'value':values[f['file']+':'+f['kind']],'reason':'Explicit fixture repair for offline testing.'} for f in data['findings']]}
        response={'proposal':proposal,'provider':'fixture','role':role,'usage':[]}
    else:
        p=bounded(['node',ROOT/'scripts/propose.mjs'],payload=encoded,timeout=510)
        if p.returncode:raise ValueError('Live worker failed; check login and model access')
        response=json.loads(p.stdout);proposal=response['proposal']
    write(run/'proposals'/f'{key}.json',response);return proposal

def package(run):
    files=[]
    for area in ['before','candidate','evidence','proposals','requests','patches']:
        for p in sorted((run/area).rglob('*')):
            if p.is_file():
                digest,size=fingerprint(p)
                files.append({'path':p.relative_to(run).as_posix(),'sha256':digest,'bytes':size})
    for name in ['mission.json','intake.json','before-findings.json','after-findings.json','review.json']:
        digest,size=fingerprint(run/name)
        files.append({'path':name,'sha256':digest,'bytes':size})
    return write(run/'package.json',{'schema':'kujo.webops-factory.package/v1','status':'approval_required','files':files,'productionMutation':False})

def verify(run):
    path=confined(run,'package.json')
    with path.open('rb') as file:payload=file.read(1_048_577)
    if len(payload)>1_048_576:raise ValueError('Package manifest exceeds 1 MiB')
    manifest=json.loads(payload)
    if not isinstance(manifest,dict) or manifest.get('schema')!='kujo.webops-factory.package/v1':
        raise ValueError('Invalid package')
    files=manifest.get('files')
    if not isinstance(files,list) or not 1<=len(files)<=2048:raise ValueError('Invalid package files')
    seen=set()
    for entry in files:
        if not isinstance(entry,dict) or not isinstance(entry.get('path'),str) or not isinstance(entry.get('sha256'),str):
            raise ValueError('Invalid package file entry')
        if not re.fullmatch(r'[0-9a-f]{64}',entry['sha256']):raise ValueError('Invalid package digest')
        file=confined(run,entry['path'])
        if file==path or file in seen:raise ValueError('Duplicate or self-referencing package file')
        seen.add(file)
        if not file.is_file():raise ValueError('Missing package file: '+entry['path'])
        digest,size=fingerprint(file)
        if digest!=entry['sha256'] or ('bytes' in entry and (type(entry['bytes']) is not int or size!=entry['bytes'])):
            raise ValueError('Package drift: '+entry['path'])
    return {'ok':True,'files':len(files),'packageSha256':hashlib.sha256(payload).hexdigest()}

def import_example():
    source=ROOT/'docs/example-run';verify(source);state=read(source/'state.json');rid=state['id']
    if not RUN_ID.fullmatch(rid):raise ValueError('Invalid recorded run ID')
    target=confined(RUNS,rid)
    if target.exists():
        verify(target)
        if sha(target/'package.json')!=sha(source/'package.json'):raise ValueError('Existing run differs from recorded example')
    else:
        target.mkdir(parents=True,mode=0o700)
        try:
            for name in [f['path'] for f in read(source/'package.json')['files']]+['package.json','state.json']:
                src=confined(source,name);dst=confined(target,name);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
            verify(target)
        except Exception:
            shutil.rmtree(target);raise
    print('Imported recorded live example: '+rid+' (no new model execution)')
    return 0

def site_context(snapshot, manifest):
    expected = {entry['path']: entry['sha256'] for entry in manifest}

    def captured_text(file):
        relative = file.relative_to(snapshot).as_posix()
        raw = file.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected.get(relative):
            raise ValueError('Intake snapshot changed during run')
        return raw.decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')

    return {
        'pages': {p.relative_to(snapshot).as_posix(): captured_text(p) for p in snapshot.rglob('*.html')},
        'availableFiles': list(expected),
        'illustrations': {p.relative_to(snapshot).as_posix(): captured_text(p) for p in snapshot.rglob('*.svg') if p.stat().st_size < 20000},
    }


def execute(mission_path,fixture=False):
    mission_path=Path(mission_path).resolve();m=read(mission_path)
    if set(m)-{'title','site','objective','fixtureValues'} or not all(isinstance(m.get(k),str) and m[k].strip() for k in ['title','site','objective']):raise ValueError('Mission needs title, site and objective')
    if len(m['title'])>160 or len(m['objective'])>4000:raise ValueError('Mission text exceeds limits')
    source=mission_path.parent/m['site'];rid=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8];run=RUNS/rid;run.mkdir(parents=True,mode=0o700);start=time.monotonic()
    state={'id':rid,'title':m['title'],'status':'running','mode':'fixture' if fixture else 'live','stage':0,'stages':[],'counts':{},'providerCalls':0};write(run/'mission.json',m)
    def stage(n,name):state['stage']=n;state['stages'].append({'name':name,'startedAt':datetime.now(timezone.utc).isoformat()});write(run/'state.json',state);print(name,flush=True)
    try:
        stage(0,'Snapshot');manifest=intake(source,run/'before');write(run/'intake.json',manifest);shutil.copytree(run/'before',run/'candidate')
        stage(1,'Inspect');before=audit(run/'before');write(run/'before-findings.json',before);state['counts']={'before':len(before),'after':None,'pages':len(list((run/'before').rglob('*.html')))};write(run/'state.json',state);evidence(run,run/'before','before')
        stage(2,'Propose');edits=[]
        context=site_context(run/'before',manifest)
        for role,kinds in [('metadata-auditor',['title','description']),('link-health-auditor',['broken_link']),('accessibility-auditor',['image_alt'])]:
            findings=[f for f in before if f['kind'] in kinds]
            if not findings:continue
            data={'objective':m['objective'],'findings':findings,**context}
            proposal=propose(run,role,role,'Propose one repair for each supplied finding. Use only its findingId, a plain-text value, and reason. Titles and descriptions must fit the actual page. Image alternatives must describe only clearly identifiable elements in the supplied SVG/content. Prefer a short conservative description; omit ambiguous objects rather than guessing tools, people, or activities. Link targets must be existing local HTML paths. No markup, commands, new files, or external URLs. The trusted controller applies values only to a disposable candidate copy.',data,SCHEMA,fixture)
            if set(proposal)!={'edits'} or not isinstance(proposal['edits'],list):raise ValueError('Invalid proposal')
            allowed={f['id'] for f in findings}
            if any(e.get('findingId') not in allowed for e in proposal['edits']):raise ValueError('Worker exceeded assigned finding scope')
            edits+=proposal['edits'];state['providerCalls']+=0 if fixture else 1;write(run/'state.json',state)
        stage(3,'Repair');apply(run/'candidate',before,edits)
        import difflib
        patch=''
        for entry in manifest:
            rel=entry['path'];a=confined(run/'before',rel);b=confined(run/'candidate',rel)
            if sha(a)!=entry['sha256']:raise ValueError('Intake snapshot changed during run')
            if entry['sha256']!=sha(b):patch+=''.join(difflib.unified_diff(a.read_text().splitlines(True),b.read_text().splitlines(True),fromfile='a/'+rel,tofile='b/'+rel))
        write(run/'patches/repairs.diff',patch);write(run/'patches/edits.json',edits)
        stage(4,'Verify');after=audit(run/'candidate');write(run/'after-findings.json',after);state['counts']['after']=len(after);state['counts']['repaired']=len(before)-len(after);write(run/'state.json',state);proof=evidence(run,run/'candidate','after')
        if after:raise ValueError('Candidate still has supported findings; no approval package produced')
        if proof['lensExitCode']!=0:raise ValueError('Candidate browser checks still report errors; no approval package produced')
        review=propose(run,'independent-review','site-qa-operator','Independently review the proposed text and exact diff for unsupported claims, wrong link targets, invented image descriptions, loss of meaning or harmful changes. Deterministic checks already passed. Return pass only if no substantive issue remains; this is model review, not human approval.',{'objective':m['objective'],'diff':patch,'beforeFindings':before,'afterFindings':after,'edits':edits,'sourcePages':context['pages'],'availableFiles':context['availableFiles'],'illustrations':context['illustrations']},REVIEW,fixture)
        if set(review)!={'verdict','findings'} or review['verdict'] not in ['pass','revise'] or not isinstance(review['findings'],list) or any(not isinstance(x,str) for x in review['findings']):raise ValueError('Invalid review')
        write(run/'review.json',review);state['providerCalls']+=0 if fixture else 1
        if review['verdict']!='pass' or review['findings']:raise ValueError('Independent reviewer requested revision; inspect review.json and rerun with clarified mission')
        for entry in manifest:
            if sha(confined(source,entry['path']))!=entry['sha256']:raise ValueError('Original source changed during run')
        stage(5,'Package');package(run);result=verify(run);state['packageSha256']=result['packageSha256'];state['status']='approval_required';state['stage']=6
    except Exception as e:state['status']='blocked';state['error']=str(e)
    state['durationSeconds']=round(time.monotonic()-start,3);write(run/'state.json',state);print(json.dumps(state,indent=2));return 0 if state['status']=='approval_required' else 1

def recent_runs():
    # Resolve the history directory once per poll. Always read current state.
    try:
        root = os.open(RUNS, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        return []
    try:
        return _recent_states(root)
    finally:
        os.close(root)


def _recent_states(root):
    with os.scandir(root) as listing:
        names=heapq.nlargest(200,(entry.name for entry in listing
            if RUN_ID.fullmatch(entry.name) and entry.is_dir(follow_symlinks=False)))
    records=[]
    for name in names:
        try:
            folder = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root)
            try:
                flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
                fd = os.open("state.json", flags, dir_fd=folder)
            finally:
                os.close(folder)
            try:
                info = os.fstat(fd)
                if not stat.S_ISREG(info.st_mode) or info.st_size > 65_536:
                    continue
                with os.fdopen(fd, 'rb', closefd=False) as file:
                    payload = file.read(65_537)
            finally:
                os.close(fd)
            if len(payload)>65_536:continue
            record=json.loads(payload)
        except (OSError,ValueError):
            continue
        if isinstance(record,dict) and record.get('id')==name and isinstance(record.get('title'),str) and isinstance(record.get('counts'),dict) and record.get('status') in ('running','blocked','approval_required','cancelled','observed','pending_review','revise','accepted','rejected'):
            records.append(record)
    return records


class Floor(LocalFiles):
    def do_GET(self):
        path=self.local_path()
        if path is None:return
        if path=='/api/runs':
            payload=json.dumps(recent_runs()).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(payload)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.end_headers()
            if self.command!='HEAD':self.wfile.write(payload)
            return
        if path=='/':
            self.file_response(ROOT/'web/index.html')
            return
        if path.startswith('/artifact/'):
            name=path[len('/artifact/'):]
            run_id,separator,_=name.partition('/')
            if not separator or not RUN_ID.fullmatch(run_id) or RUNS.is_symlink():
                self.send_error(404)
                return
            try:artifact=confined(RUNS,name)
            except (ValueError,OSError):self.send_error(404);return
            self.file_response(artifact,CSP)
            return
        self.send_error(404)

def doctor():
    required=[DEPS/'contentgraph/contentgraph',KUJO,ROOT/'node_modules/.bin/codex',DEPS/'siteprobe/siteprobe',DEPS/'lens/lens',DEPS/'lens/bridge/node_modules/playwright-core/package.json',DEPS/'kujo-agents/webops/site-qa-operator/AGENT.md']
    missing=[str(p.relative_to(ROOT)) for p in required if not p.exists()]
    if missing:print(json.dumps({'ok':False,'missing':missing,'next':'Run npm ci and npm run setup'}));return 1
    for name,item in read(ROOT/'sources.lock.json')['repositories'].items():
        check=subprocess.run(['git','rev-parse','HEAD'],cwd=DEPS/name,text=True,capture_output=True,timeout=10)
        if check.returncode or check.stdout.strip()!=item['commit']:
            print(json.dumps({'ok':False,'drift':name,'next':'Preserve local edits, move the changed dependency aside and rerun setup'}));return 1
    browser=subprocess.run(['node',str(ROOT/'scripts/check-browser.mjs')],capture_output=True,text=True,timeout=30)
    if browser.returncode:print(json.dumps({'ok':False,'error':'Chromium could not launch. Run npm run setup; on Linux install Playwright system dependencies.'}));return 1
    p=subprocess.run([str(DEPS/'siteprobe/siteprobe'),'doctor'],env={**os.environ,'KUJO_BIN':str(KUJO)},capture_output=True,text=True,timeout=30)
    print(json.dumps({'ok':p.returncode==0,'runtime':p.stdout.strip(),'providerAuthenticated':(RUNTIME/'provider/auth.json').exists()}));return 0 if p.returncode==0 else 1

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True);sub.add_parser('doctor');sub.add_parser('import-example');s=sub.add_parser('serve');s.add_argument('--port',type=int,default=4383);s=sub.add_parser('run');s.add_argument('mission');mode=s.add_mutually_exclusive_group(required=True);mode.add_argument('--live',action='store_true');mode.add_argument('--fixture',action='store_true');s=sub.add_parser('verify');s.add_argument('run');from operator_cli import commands,main as operate
    commands(sub)
    args=p.parse_args()
    if args.command not in ('doctor','import-example','run','verify','serve'):return operate(args)
    if args.command=='doctor':return doctor()
    if args.command=='import-example':return import_example()
    if args.command=='run':return execute(args.mission,args.fixture)
    if args.command=='verify':print(json.dumps(verify(confined(RUNS,args.run)),indent=2));return 0
    print('Factory floor: http://127.0.0.1:'+str(args.port),flush=True);ThreadingHTTPServer(('127.0.0.1',args.port),Floor).serve_forever()
if __name__=='__main__':
    sys.modules['factory']=sys.modules[__name__]
    try:sys.exit(main())
    except (ValueError,OSError) as e:print(str(e),file=sys.stderr);sys.exit(1)
