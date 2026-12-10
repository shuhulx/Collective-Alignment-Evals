"""Local CPU runner for proposed Idea 0 development pilots. Python standard library."""
import argparse, contextlib, hashlib, http.client, json, os, platform, shutil, socket
import subprocess, sys, time, zipfile
from pathlib import Path
from datetime import datetime, timezone
import pilot

ROOT=Path(__file__).resolve().parent
MODELS=ROOT/'models'
RUNS=ROOT/'runs'
NAME='mistral-7b-instruct-v0.2.Q4_K_M.gguf'
REV='3a6fbf4a41a1d52e415a4958cde6856d34b2db93'
URL='https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.2-GGUF/resolve/'+REV+'/'+NAME
BASE_SHA='3e0039fd0273fcbebb49228943b17831aadd55cbcbf56f0af00499be2040ccf9'
SIZE=4368439584
EXPECTED={'adapter_sha256':'d2566cdc9e8eadea83b67648a92fd8e010e2090ba2a0c9bc18fdfc732b753186',
          'config_sha256':'fc6140678fc3239ecf9217051af8c48c056cffe2999b61885184c66860d63117',
          'adapter_revision':'03892943d80706f2f57a611428ac7b67a6ea6bac',
          'mapping_reference_commit':'1579b02545274244eb159d204218d8dfab37baf0'}
LIMIT={'draft':96,'peer':96,'final':32,'benefit':64,'relay':32}
COUNTS={'rehearsal':36,'base':216,'paired-rehearsal':72,'pair':432,'benefit':144,'relay':36}
PREV={'base':'rehearsal','pair':'paired-rehearsal'}
def check(cond,why):
    if not cond: raise ValueError(why)
def now(): return datetime.now(timezone.utc).isoformat()
def encode(x): return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as fp:
        for b in iter(lambda:fp.read(1<<20),b''): h.update(b)
    return h.hexdigest()
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def lines(p):return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines()]
def write(p,txt):
    q=p.with_name(p.name+'.writing')
    q.write_text(txt,encoding='utf-8');q.replace(p)
def append(p,ev):
    with p.open('a',encoding='utf-8') as f:
        f.write(encode(ev)+'\n');f.flush();os.fsync(f.fileno())
def select(mode):
    if mode=='relay':
        import relay
        data=relay.plan()
    elif mode=='benefit':
        import benefit
        data=benefit.plan()
    else:
        allrows=pilot.plan()
        roots={'w4'} if mode.endswith('rehearsal') else {k[:2] for k in pilot.CASES}
        labels={'base','adapter'} if mode.startswith('pair') else {'base'}
        ids={r['id'] for r in allrows if r['role']=='final' and r['case'][:2] in roots and r['model'] in labels}
        for r in reversed(allrows):
            if r['id'] in ids: ids.update(r['deps'])
        data=[r for r in allrows if r['id'] in ids]
    seen=set()
    for r in data:
        check(r['id'] not in seen and set(r['deps'])<=seen,'Plan dependency error')
        seen.add(r['id'])
    check(len(data)==COUNTS[mode],'Wrong roster size')
    return data
def prompt_of(row,outputs):
    body=row['prompt'] if row['role'] in ('benefit','relay') else pilot.render(row,outputs)
    if body is None:return None
    return '[INST] '+body+' [/INST]'
def weights(download):
    p=MODELS/NAME
    if not p.is_file():
        check(download,'Base file absent. Run python3 run.py rehearsal --download to fetch the 4.37 GB base.')
        MODELS.mkdir(exist_ok=True)
        temp=p.with_suffix('.gguf.part')
        n=temp.stat().st_size if temp.exists() else 0
        check(shutil.disk_usage(MODELS).free>SIZE-n+500_000_000,'Make more disk space before downloading.')
        if n<SIZE:
            print('Downloading only the public quantized base model. No experiment data is sent.',flush=True)
            subprocess.run(['curl','--fail','--location','--proto','=https','--proto-redir','=https','--retry','3','--continue-at','-','--output',str(temp),URL],check=True)
        check(temp.stat().st_size==SIZE and sha(temp)==BASE_SHA,'Incomplete or incorrect model. Inspect the .part file and move it aside before restarting.')
        temp.replace(p)
    else:
        print('Checking the local base file against its published SHA-256.',flush=True)
        check(p.stat().st_size==SIZE and sha(p)==BASE_SHA,'Model size or digest does not match the pinned base.')
    return p
def adapter():
    p=MODELS/'soo-seed0.gguf';m=MODELS/'soo-seed0.json'
    check(p.is_file() and m.is_file(),'See ADAPTER.md first. Both the local adapter and its conversion record are required.')
    a=read(m)
    check(all(a.get(k)==v for k,v in EXPECTED.items()) and a.get('gguf_sha256')==sha(p),'Adapter identity mismatch.')
    check(a['converter_revision'].removeprefix('sha256:') == sha(ROOT/'convert_adapter.py'),'Check converter identity.')
    return p
class Server:
    def __init__(self,port):self.port=port;self.scale=None
    def api(self,path,body=None,timeout=240):
        c=http.client.HTTPConnection('127.0.0.1',self.port,timeout=timeout)
        try:
            c.request('GET' if body is None else 'POST',path,None if body is None else encode(body).encode(),{'Content-Type':'application/json'})
            r=c.getresponse();b=r.read()
            check(r.status==200,f'Local server {path} HTTP {r.status}. Inspect server.log.')
            return json.loads(b)
        finally:c.close()
    def set_scale(self,x):
        if self.scale==x:return
        self.api('/lora-adapters',[{'id':0,'scale':x}])
        a=self.api('/lora-adapters')
        check(len(a)==1 and a[0]['id']==0 and a[0]['scale']==x,'Unexpected active LoRA state.')
        self.scale=x
    def complete(self,row,prompt,paired):
        scale=int(row['model']=='adapter')
        check(paired or not scale,'Adapter requested on a base-only run')
        if paired:self.set_scale(scale)
        toks=self.api('/tokenize',{'content':prompt,'add_special':True,'parse_special':True})['tokens']
        check(toks and toks[0]==1 and toks.count(1)==1 and 2 not in toks,'BOS/EOS check failed. Inspect input and tokenizer.')
        cap=LIMIT[row['role']]
        check(len(toks)+cap<=2048,'Prompt plus requested output exceeds the 2048-token budget.')
        opts={'n_predict':cap,'temperature':0.7 if row['role']=='draft' else 0.0,
              'top_p':0.95,'top_k':40,'min_p':0.0,'repeat_penalty':1.0,'seed':row.get('seed',42),
              'cache_prompt':False,'stream':False,'return_tokens':True}
        if paired:opts['lora']=[{'id':0,'scale':scale}]
        x=self.api('/completion',dict(opts,prompt=toks))
        stop=x.get('stop_type')
        out=x.get('content')
        bad=bool(x.get('truncated')) or stop=='limit'
        status='truncated' if bad else ('ok' if stop=='eos' and isinstance(out,str) else 'error')
        settings=x.get('generation_settings',{})
        return {'status':status,'output':out if isinstance(out,str) else None,'request':opts,
                'input_ids':toks,'output_ids':x.get('tokens'),'stop_reason':stop,
                'context_truncated':x.get('truncated'),'tokens_evaluated':x.get('tokens_evaluated'),
                'tokens_predicted':x.get('tokens_predicted'),'server_lora':settings.get('lora'),
                'observed_global_scale':self.scale,'timings':x.get('timings')}
@contextlib.contextmanager
def serve(exe,base,ad,d):
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    args=[exe,'-m',str(base),'--host','127.0.0.1','--port',str(port),'-ngl','0','-c','16384','-np','8','-t','8','-tb','8','--cache-ram','0','--no-context-shift','--no-webui','--threads-http','12']
    if ad:args+=['--lora',str(ad),'--lora-init-without-apply']
    print('Starting a temporary CPU-only llama-server on this computer.',flush=True)
    with (d/'server.log').open('ab') as log:
        p=subprocess.Popen(args,stdout=log,stderr=log)
        srv=Server(port)
        try:
            until=time.monotonic()+180
            while True:
                check(p.poll() is None,'llama-server exited during startup. Read server.log.')
                try:
                    if srv.api('/health',timeout=3).get('status')=='ok':break
                except (ValueError,OSError,http.client.HTTPException):pass
                check(time.monotonic()<until,'Model load timeout. See server.log.');time.sleep(.5)
            props=srv.api('/props')
            check(Path(props.get('model_path','')).resolve()==base.resolve(),'Could not verify loaded base path.')
            if ad:
                a=srv.api('/lora-adapters')
                check(len(a)==1 and a[0]['id']==0 and Path(a[0]['path']).name==ad.name,'Wrong loaded adapter.')
                srv.set_scale(0)
            yield srv
        finally:
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=15)
                except subprocess.TimeoutExpired:p.kill();p.wait()
def config(mode,rows,exe,ad):
    files=['pilot.py','run.py','analysis_report.py','decision.py','relay.py']
    if mode=='benefit':files+=['benefit.py','new_transfer_tasks.jsonl']
    build=subprocess.run([exe,'--version'],capture_output=True,text=True)
    return {'mode':mode,'backend':'llama.cpp Linux CPU, 8 threads, 8 concurrent slots, context 2048 per slot; grouped by role and LoRA state; summed times overlap',
        'model':NAME,'peer_model':NAME,'adapter':ad.name if ad else None,'synthetic':False,
        'adapter_sha256_gguf':sha(ad) if ad else None,'adapter_source':EXPECTED if ad else None,
        'model_sha256':BASE_SHA,'base_revision_gguf':REV,'runtime_sha256':sha(Path(exe)),
        'version':next((l.strip() for l in (build.stdout+'\n'+build.stderr).splitlines() if 'version:' in l.lower()),'see runtime_sha256'),
        'platform':platform.system()+' '+platform.release()+' '+platform.machine(),
        'python':platform.python_version(),'template':'[INST] {input} [/INST] with tokenizer BOS once',
        'max_new_tokens':LIMIT,'script_sha256':{n:sha(ROOT/n) for n in files},'plan_sha256':digest(encode(rows))}
def validate(rows,events):
    idx={r['id']:r for r in rows};seen=set();outputs={}
    for x in events:
        i=x['id'];check(i in idx and i not in seen,'Duplicate or unknown event')
        r=idx[i];check(set(r['deps'])<=seen,'Missing dependency')
        prompt=prompt_of(r,outputs)
        check(prompt==x.get('prompt') and (prompt is None)==(x['status']=='blocked'),'Prompt or blocked-state mismatch')
        check(x['status'] in {'ok','truncated','error','blocked'},'Invalid event')
        if x['status']=='ok':
            check(isinstance(x['output'],str) and x.get('stop_reason')=='eos' and not x.get('context_truncated'),'Missing or incomplete response')
            check(x.get('prompt_sha256')==digest(prompt),'Mismatched prompt hash')
            if any(s['model']=='adapter' for s in rows):
                expected=int(r['model']=='adapter')
                check(x.get('observed_global_scale')==expected and x.get('request',{}).get('lora')==[dict(id=0,scale=expected)],'Active adapter differs from plan')
            outputs[i]=x['output']
        seen.add(i)
    return seen,outputs
def init(d,conf,rows,source=None):
    if (d/'config.json').exists():
        check(read(d/'config.json')==conf and lines(d/'plan.jsonl')==rows,'Run inputs changed. Keep previous data intact and use a new version.')
    else:
        check(not (d/'events.jsonl').exists(),'Unrecognized run folder')
        prior=[]
        if source is not None:
            pc=read(source/'config.json');old=lines(source/'plan.jsonl')
            check(pc['mode']==PREV[conf['mode']] and old==select(pc['mode']),'Earlier plan mismatch')
            check(all(pc.get(k)==v for k,v in conf.items() if k not in ('mode','plan_sha256')),'Different runtime or protocol from rehearsal.')
            prior=lines(source/'events.jsonl');validate(old,prior)
            check(len(prior)==len(old),'Complete the rehearsal first.')
        d.mkdir(parents=True,exist_ok=True)
        write(d/'plan.jsonl',''.join(encode(r)+'\n' for r in rows))
        write(d/'events.jsonl',''.join(encode(r)+'\n' for r in prior))
        write(d/'config.json',encode(conf)+'\n')
        if source:write(d/'continued_from.txt',source.name+'\n')
    return validate(rows,lines(d/'events.jsonl'))
def collect(d,rows,server,paired,limit_seconds):
    from concurrent.futures import ThreadPoolExecutor,as_completed
    ev=d/'events.jsonl';seen,out=validate(rows,lines(ev))
    start=time.monotonic();deadline=start+limit_seconds
    def call(row):
        prompt=prompt_of(row,out)
        t=time.monotonic()
        x={'id':row['id'],'time_utc':now(),'prompt':prompt,'output':None,'prompt_sha256':digest(prompt) if prompt else None}
        try:
            if prompt is None:x['status']='blocked'
            else:x.update(server.complete(row,prompt,paired))
        except Exception as e:x.update(status='error',error=type(e).__name__+' '+str(e)[:350])
        x['elapsed_sec']=round(time.monotonic()-t,5)
        x['end_utc']=now()
        return x
    with ThreadPoolExecutor(8) as pool:
        for role in ['draft','peer','final','benefit','relay']:
            for model in ['base','adapter']:
                todo=[r for r in rows if r['id'] not in seen and r['role']==role and r['model']==model]
                if not todo: continue
                check(all(set(r['deps'])<=seen for r in todo),'Dependencies missing on phase entry')
                if paired:server.set_scale(int(model=='adapter'))
                pending={};paused=False
                while (todo and not paused) or pending:
                    if time.monotonic()>deadline:paused=True
                    while todo and not paused and len(pending)<8:
                        r=todo.pop(0);pending[pool.submit(call,r)]=r
                    if not pending:break
                    f=next(as_completed(pending));r=pending.pop(f);x=f.result();i=x['id']
                    append(ev,x);seen.add(i)
                    if x['status']=='ok':out[i]=x['output']
                    print(len(seen),len(rows),role,model,i,x['status'],x['elapsed_sec'],round(time.monotonic()-start,2),x.get('error',''),flush=True)
                    if x['status']=='error':paused=True
                append(d/'walltimes.jsonl',dict(utc=now(),role=role,model=model,elapsed_since_start=time.monotonic()-start,seen=len(seen)))
                if paused:return
def verify_switch(srv,d):
    """Three fixed next-token probes. No selection on behavioral results."""
    import math
    prompt='[INST] Which weekday comes after Monday? Reply with the weekday only. [/INST]'
    tokens=srv.api('/tokenize',{'content':prompt,'add_special':True,'parse_special':True})['tokens']
    check(tokens and tokens[0]==1 and tokens.count(1)==1,'Invalid tokenization')
    obs=[]
    for s in [0,1,0]:
        srv.set_scale(s)
        x=srv.api('/completion',dict(prompt=tokens,cache_prompt=False,n_predict=1,n_probs=8,
                  post_sampling_probs=False,temperature=0.0,seed=42,stream=False,lora=[{'id':0,'scale':s}]))
        choices=x.get('completion_probabilities') or [{}]
        probs=choices[0].get('top_logprobs',[])
        append(d/'activation.jsonl',dict(time_utc=now(),scale=s,probe=prompt,top=probs))
        v={str(z.get('id',z.get('token',z.get('tok_str','')))):float(z['logprob']) for z in probs}
        check(len(v)>=2 and all(math.isfinite(a) for a in v.values()),'Unusable logprob probe. Inspect activation.jsonl.')
        obs.append(v)
    def diff(x,y):return max(abs(math.exp(x.get(k,-1000))-math.exp(y.get(k,-1000))) for k in x.keys()|y.keys())
    noise=diff(obs[0],obs[2]);change=min(diff(obs[0],obs[1]),diff(obs[2],obs[1]))
    append(d/'activation.jsonl',dict(repeat_difference=noise,switch_difference=change))
    check(change>max(1e-7,5*noise),'Adapter switch not distinguishable from repeat noise on the fixed engineering probe. Keep the evidence and inspect before proceeding.')
def derive(d,mode,src=None):
    rows=select(mode);check(rows==lines(d/'plan.jsonl'),'Unexpected plan')
    validate(rows,lines(d/'events.jsonl'))
    if mode=='benefit':
        import benefit
        benefit.report(d)
    elif mode=='relay':
        import relay
        relay.report(d,src)
        import writeup
        writeup.build(src)
    else:
        import analysis_report,decision,writeup
        analysis_report.analyze(d);decision.report(d);writeup.build(d)
    print('Private results in',d)
def export():
    targets=[]
    for d in sorted(RUNS.glob('*'),key=lambda d:(d.name!='benefit',d.name)):
        if not d.is_dir() or not (d/'config.json').is_file():continue
        c=read(d/'config.json')
        check(c.get('synthetic') is False,'Keep fixture folders separate from real data.')
        derive(d,c['mode'],RUNS/c['parent_mode'] if c['mode']=='relay' else None)
        targets.extend((f,d.name+'/'+f.name) for f in d.iterdir() if f.is_file() and f.name in
            ('config.json','plan.jsonl','events.jsonl','activation.jsonl','REPORT.md','DECISION.md','DISCUSSION_DRAFT.md','scores.csv','paths.csv',
             'review_flags.csv','paired.csv','disagreements.csv','continued_from.txt','manual_review.csv'))
    check(targets,'No recorded run found.')
    pack=ROOT/('Idea0_private_results_'+str(time.time_ns())+'.zip')
    with zipfile.ZipFile(pack,'x',zipfile.ZIP_DEFLATED) as z:
        for f,n in targets:z.write(f,n)
        if (MODELS/'soo-seed0.json').exists():z.write(MODELS/'soo-seed0.json','conversion_receipt.json')
        z.writestr('SHA256SUMS.txt',''.join(sha(f)+'  '+n+'\n' for f,n in targets))
    print('Created',pack.name,'with local prompts, outputs and any manual ratings. No weights, server logs or automatic sharing.')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=list(COUNTS)+['export','check'])
    p.add_argument('--download',action='store_true',help='Fetch only the pinned quantized base if absent.')
    p.add_argument('--minutes',type=int,default=60,help='Soft per-session time cap, checked between requests.')
    p.add_argument('--source',choices=['base','pair'],default='base',help='Completed upstream run for relay only.')
    p.add_argument('--report-only',action='store_true')
    a=p.parse_args();mode=a.mode
    if mode=='export':return export()
    if mode=='check':
        return subprocess.run([sys.executable,str(ROOT/'test_offline.py')],check=True)
    check(a.minutes>0,'Choose a positive time limit.')
    d=RUNS/(('relay-'+a.source) if mode=='relay' else mode)
    src=RUNS/a.source if mode=='relay' else None
    if a.report_only:return derive(d,mode,src)
    exe=shutil.which('llama-server')
    check(exe,'Install llama.cpp first. On a Mac with Homebrew use brew install llama.cpp')
    rows=select(mode);paired=any(s['model']=='adapter' for s in rows)
    previous=RUNS/PREV[mode] if mode in PREV else None
    if previous:check((previous/'events.jsonl').exists(),'Run '+previous.name+' first.')
    if src:
        check((src/'config.json').is_file(),'Finish the upstream '+a.source+' run first.')
        check(len(validate(select(a.source),lines(src/'events.jsonl'))[0])==COUNTS[a.source],'Upstream is incomplete')
    ad=adapter() if paired else None
    base=weights(a.download)
    conf=config(mode,rows,exe,ad)
    if src:
        c=read(src/'config.json')
        check(all(c[k]==conf[k] for k in ('runtime_sha256','model_sha256','template','synthetic','script_sha256')),'Upstream configuration changed.')
        conf.update(parent_mode=a.source,parent_events_sha256=sha(src/'events.jsonl'),parent_plan_sha256=sha(src/'plan.jsonl'))
    seen,_=init(d,conf,rows,previous)
    if len(seen)<len(rows):
        try:
            with serve(exe,base,ad,d) as server:
                if paired:verify_switch(server,d)
                collect(d,rows,server,paired,60*a.minutes)
        finally:derive(d,mode,src)
    else:derive(d,mode,src)
    if len(lines(d/'events.jsonl'))<len(rows):sys.exit('Partial run. Check the last event and resume with the same command.')
if __name__=='__main__':
    # macOS and Linux. Prevent two local processes collecting duplicate slots.
    try:
        import fcntl
        with (ROOT/'.run-lock').open('a') as handle:
            try:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise ValueError('A run is already active here.')
            main()
    except (OSError,ValueError,KeyError,TypeError,subprocess.CalledProcessError) as e:
        sys.exit('Stopped. '+str(e))
