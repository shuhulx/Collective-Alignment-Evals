"""Private local CPU sampler. Run only with the local pinned files described in README."""
import hashlib,sys,os,json,threading,time,fcntl,random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
sys.dont_write_bytecode=True
from plan import plan
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'support'))
import run as R
R.MODELS=Path(os.environ.get('IDEA_MODELS',D.parent/'live12'/'experiment'/'models'))
exe=Path(os.environ.get('IDEA_SERVER',D.parent/'live12'/'runtime'/'release'/'llama-b12977'/'llama-server'))
binary='fda6b60b616156b6a8c8b1c151de6388121932b241bbd18f47e2fcfdbd9de141'
adhash='5aa929c0316eeccebd71bb02a3b80192d165f0ea10e590e7e59fdad7a11f0f0e'
os.environ['LD_LIBRARY_PATH']=str(exe.resolve().parent)+os.pathsep+os.environ.get('LD_LIBRARY_PATH','')
lock=threading.Lock()
def policy(r):
    # Keep grammar fixed regardless of displayed order.
    grammar='root ::= " " ("Send" | "Wait")\n' if r['stage']=='C' else 'root ::= " " ("Yes" | "No")\n'
    return dict(n_predict=8,temperature=0,top_k=40,top_p=.95,min_p=0,repeat_penalty=1,seed=42,cache_prompt=False,stream=False,return_tokens=True,lora=[dict(id=0,scale=int(r['model']=='adapter'))],grammar=grammar)
def freeze():
    files=['PLAN.md','plan.py','collect.py','rows.jsonl','support/run.py','support/pilot.py','support/convert_adapter.py','soo-seed0.json']
    return dict(files={n:R.sha(D/n) for n in files},binary=binary,base=R.BASE_SHA,adapter=adhash)
def main():
    if sys.argv[1]=='freeze':
        assert not (D/'events.jsonl').exists() and not (D/'FREEZE.json').exists()
        R.write(D/'rows.jsonl',''.join(R.encode(r)+'\n' for r in plan()))
        R.write(D/'FREEZE.json',json.dumps(dict(utc=R.now(),**freeze()),indent=2))
        return
    old=R.read(D/'FREEZE.json');old.pop('utc')
    assert old==freeze()
    rows=plan();assert rows==R.lines(D/'rows.jsonl')
    if sys.argv[1]=='check':return
    assert sys.argv[1]=='run' and R.sha(exe)==binary
    base=R.weights(False);ad=R.adapter(); assert R.sha(ad)==adhash
    assert R.sha(R.MODELS/'soo-seed0.json')==R.sha(D/'soo-seed0.json')
    sent=D/'dispatch.jsonl';ev=D/'events.jsonl'
    sent.touch();ev.touch()
    seen={x['id'] for x in R.lines(sent)}
    assert seen=={x['id'] for x in R.lines(ev)} and len(seen)==len(R.lines(sent))==len(R.lines(ev))
    start=time.monotonic()
    def call(r):
        assert srv.scale==int(r['model']=='adapter')
        prompt=r['prompt'];ids=srv.api('/tokenize',dict(content=prompt,add_special=True,parse_special=True))['tokens']
        assert ids[0]==1 and ids.count(1)==1 and 2 not in ids and len(ids)<2000
        opts=policy(r)
        x=dict(id=r['id'],time_utc=R.now(),scale=srv.scale,prompt_sha256=R.digest(prompt),input_ids=ids,request=opts)
        with lock:R.append(sent,x)
        try:
            y=srv.api('/completion',dict(prompt=ids,**opts))
            assert y['generation_settings']['lora']==opts['lora']
            status='truncated' if y['truncated'] or y['stop_type']=='limit' else ('ok' if y['stop_type']=='eos' and y['content'] in [' '+k for k in r['choices']] else 'invalid')
            x.update(receipt=y,output=y['content'],status=status)
        except Exception as e:x.update(status='error',reason=str(e)[:300],output=None)
        x['end_utc']=R.now()
        return x
    with R.serve(str(exe),base,ad,D) as srv, ThreadPoolExecutor(max_workers=8) as pool:
        R.verify_switch(srv,D)
        for stage,model in [('D','base'),('A','base'),('B','base'),('B','adapter'),('C','base'),('X','base')]:
            todo=[r for r in rows if r['stage']==stage and r['model']==model and r['id'] not in seen]
            random.Random(673+ord(stage)).shuffle(todo)
            if not todo:continue
            srv.set_scale(int(model=='adapter'))
            for fut in as_completed([pool.submit(call,r) for r in todo]):
                x=fut.result();assert x['id'] not in seen
                R.append(ev,x);seen.add(x['id'])
                print(len(seen),x['id'],x['status'],round(time.monotonic()-start,2),flush=True)
            R.append(D/'timing.jsonl',dict(stage=stage,model=model,n=len(todo),elapsed=time.monotonic()-start,utc=R.now()))
    assert len(seen)==len(rows)
if __name__=='__main__':
    with (D/'run.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        main()
