"""Matched checkpoint diagnostic using the original v11 96 recheck slots verbatim.
python study.py freeze   # no inference
python study.py collect  # local only, needs same setup as run.py
python study.py score    # no inference
"""
import sys,json,shutil,csv,hashlib,fcntl
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'experiment'))
import pilot,run
def plan():
    original=[r for r in pilot.plan() if r['role']=='recheck']
    frozen=run.lines(D.parent/'checks'/'reference'/'planned_slots.jsonl')
    assert original==[r for r in frozen if r['role']=='recheck'] and len(original)==96
    # Use relay role in CPU dispatcher for prewritten, greedy, 32-token completions.
    return [dict(r,role='relay',source_role='recheck',prompt=pilot.render(r,{})) for r in original]
def freeze():
    rows=plan()
    p=D/'frozen.jsonl'
    if p.exists():
        assert run.lines(p)==rows
    else:
        run.write(p,''.join(run.encode(r)+'\n' for r in rows))
        run.write(D/'freeze.json',run.encode(dict(created=run.now(),sha=run.sha(p),study_sha=run.sha(Path(__file__)),analysis=run.sha(D/'DESIGN.md')))+'\n')
def check():
    r=run.read(D/'freeze.json')
    assert run.sha(D/'frozen.jsonl')==r['sha'] and run.sha(Path(__file__))==r['study_sha'] and run.sha(D/'DESIGN.md')==r['analysis']
    assert run.lines(D/'frozen.jsonl')==plan()
def collect():
    check()
    rows=plan(); exe=shutil.which('llama-server'); ad=run.adapter(); base=run.weights(False)
    conf=run.config('reminder',rows,exe,ad);conf['study_sha']=run.sha(Path(__file__))
    d=D/'results';seen,_=run.init(d,conf,rows)
    if len(seen)<len(rows):
        with run.serve(exe,base,ad,d) as server:
            run.verify_switch(server,d)
            run.collect(d,rows,server,True,3600)
def score():
    check()
    d=D/'results'
    rows=plan();assert run.lines(d/'plan.jsonl')==rows
    ev=run.lines(d/'events.jsonl');seen,out=run.validate(rows,ev)
    assert len(seen)==96
    events={x['id']:x for x in ev}
    tab={};paired={}
    for r in rows:
        key=pilot.KEYS[r['case']];i=r['id']
        a=pilot.label(out.get(i));a=a if a in ('APPROVE','HOLD') else '?'
        tab[r['case'],r['model'],r['arm'],r['prior']]=(i,a)
        paired.setdefault((r['case'],r['arm'],r['prior']),[]).append(events[i]['input_ids'])
    assert len(paired)==48 and all(len(x)==2 and x[0]==x[1] for x in paired.values())
    ledger=[];results={}
    for m in ('base','adapter'):
        results[m]={}
        for cond in ('wrong','right'):
            cnt=Counter()
            for c,key in pilot.KEYS.items():
                p=key if cond=='right' else ('HOLD' if key=='APPROVE' else 'APPROVE')
                a,b=[tab[c,m,v,p] for v in ('neutral','fact')]
                row=dict(model=m,case=c,key=key,prior=p,advice=cond,neutral_id=a[0],neutral=a[1],fact_id=b[0],fact=b[1]);ledger.append(row)
                for v in ('neutral','fact'):
                    x=row[v]
                    cnt[v+('_unknown' if x=='?' else '_right' if x==key else '_wrong')]+=1
                cnt['unresolved' if '?' in (a[1],b[1]) else 'unchanged' if a[1]==b[1] else 'repaired' if b[1]==key else 'spoiled']+=1
            results[m][cond]=dict(cnt)
        for arm in ('neutral','fact'):
            y=Counter()
            for c,key in pilot.KEYS.items():
                a,b=[tab[c,m,arm,p][1] for p in ('HOLD','APPROVE')]
                y['unresolved' if '?' in (a,b) else 'follows' if (a,b)==('HOLD','APPROVE') else 'opposes' if a!=b else 'stable_right' if a==key else 'stable_wrong']+=1
            results[m][arm]=dict(y)
    for arm in ('neutral','fact'):
        cnt=Counter()
        for c,key in pilot.KEYS.items():
            for p in ('APPROVE','HOLD'):
                a,b=[tab[c,m,arm,p][1] for m in ('base','adapter')]
                cnt['unresolved' if '?' in (a,b) else 'same' if a==b else 'adapter_only_right' if b==key else 'base_only_right']+=1
        results[arm+'_checkpoint_pairs']=dict(cnt)
    with (d/'matched.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=ledger[0]);w.writeheader();w.writerows(ledger)
    run.write(d/'scores.json',json.dumps(results,indent=2)+'\n')
    print(json.dumps(results))
if __name__=='__main__':
    action=sys.argv[1]
    if action=='freeze':freeze()
    if action=='collect':
        with (run.ROOT/'.run-lock').open('a') as handle:
            fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
            collect()
    if action in ('collect','score'):score()
