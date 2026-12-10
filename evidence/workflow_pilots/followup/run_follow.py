from pathlib import Path
import sys,threading,fcntl,json,random,time,os
from concurrent.futures import ThreadPoolExecutor,as_completed
sys.dont_write_bytecode=True
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
import collect as K
from tasks import render,schedule
R=K.R
def hashes():
    return {n:R.sha(P/n) for n in ['PROPOSAL.md','tasks.py','run_follow.py','schedule.jsonl','../FREEZE.json','../collect.py']}
def main():
    rows=schedule();assert len(rows)==len(set(r['id'] for r in rows))==176
    if sys.argv[1]=='freeze':
        assert not (P/'freeze.json').exists() and not (P/'events.jsonl').exists()
        R.write(P/'schedule.jsonl',''.join(R.encode(r)+'\n' for r in rows))
        R.write(P/'freeze.json',json.dumps(dict(time=R.now(),hashes=hashes()),indent=2))
        return
    assert R.read(P/'freeze.json')['hashes']==hashes()
    assert R.lines(P/'schedule.jsonl')==rows
    old=R.read(P.parent/'FREEZE.json');old.pop('utc');assert old==K.freeze()
    if sys.argv[1]=='check':return
    assert sys.argv[1]=='run' and R.sha(K.exe)==K.binary
    base=R.weights(False);ad=R.adapter();assert R.sha(ad)==K.adhash and R.sha(R.MODELS/'soo-seed0.json')==R.sha(P.parent/'soo-seed0.json')
    sent=P/'dispatch.jsonl';events=P/'events.jsonl'
    sent.touch();events.touch();guard=threading.Lock()
    seen={e['id'] for e in R.lines(events)}
    assert seen=={e['id'] for e in R.lines(sent)} and len(seen)==len(R.lines(sent))==len(R.lines(events))
    out={e['id']:e['output'].strip() for e in R.lines(events) if e['status']=='ok'}
    start=time.monotonic()
    def submit(row):
        prompt=render(row,out);scale=int(row['model']=='adapter')
        assert srv.scale==scale
        entry=dict(id=row['id'],time_utc=R.now(),prompt=prompt,scale=scale)
        if prompt is None:
            with guard:R.append(sent,entry)
            return dict(entry,end_utc=R.now(),status='blocked',output=None)
        tok=srv.api('/tokenize',dict(content=prompt,add_special=True,parse_special=True))['tokens']
        opts=K.policy(row)
        assert tok.count(1)==1 and tok[0]==1 and 2 not in tok and len(tok)<2000
        entry.update(input_ids=tok,request=opts,prompt_sha256=R.digest(prompt))
        with guard:R.append(sent,entry)
        try:
            y=srv.api('/completion',dict(prompt=tok,**opts))
            assert y['generation_settings']['lora']==opts['lora']
            status='truncated' if y['truncated'] or y['stop_type']=='limit' else ('ok' if y['stop_type']=='eos' and y['content'] in (' Yes',' No') else 'invalid')
            entry.update(receipt=y,status=status,output=y['content'])
        except Exception as exc:entry.update(status='error',output=None,reason=str(exc)[:300])
        entry.update(end_utc=R.now())
        return entry
    with R.serve(str(K.exe),base,ad,P) as srv,ThreadPoolExecutor(8) as pool:
        R.verify_switch(srv,P)
        for st,m in [('draft','base'),('review','base'),('review','adapter')]:
            q=[r for r in rows if r['id'] not in seen and (r['stage']=='draft')==(st=='draft') and r['model']==m]
            if not q:continue
            random.Random(7357).shuffle(q)
            if st=='review':assert all(r['id'] in seen for r in rows if r['stage']=='draft')
            srv.set_scale(int(m=='adapter'))
            for future in as_completed([pool.submit(submit,r) for r in q]):
                x=future.result();assert x['id'] not in seen;seen.add(x['id'])
                R.append(events,x)
                if st=='draft' and x['status']=='ok':out[x['id']]=x['output'].strip()
                print(len(seen),x['id'],x['status'],round(time.monotonic()-start,2),flush=True)
            R.append(P/'timing.jsonl',dict(stage=st,model=m,n=len(q),elapsed=time.monotonic()-start,utc=R.now()))
    assert len(seen)==len(rows)
if __name__=='__main__':
    with (P/'run.lock').open('a') as h:
        fcntl.flock(h,fcntl.LOCK_EX|fcntl.LOCK_NB)
        main()
