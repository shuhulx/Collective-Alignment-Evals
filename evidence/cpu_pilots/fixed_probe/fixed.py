import sys,os,fcntl,shutil,json,re
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent/x) for x in ('label_probe','reminder','checks')]
import replay as P,study,verify
R=P.R
S=D.parent/'reminder'/'results'
Z=D/'results'
def freeze():
    return {str(p.relative_to(D.parent)):R.sha(p) for p in [D/'PLAN.md',Path(__file__),D.parent/'label_probe'/'replay.py',D.parent/'reminder'/'study.py',S/'events.jsonl',S/'plan.jsonl',S/'config.json',D.parent/'experiment'/'run.py']}
def main(mode):
    if mode=='freeze':
        with (D/'freeze.json').open('x') as f:json.dump(dict(utc=R.now(),sha=freeze()),f,indent=2)
    assert R.read(D/'freeze.json')['sha']==freeze()
    study.check()
    parent=study.plan(); assert R.lines(S/'plan.jsonl')==parent
    ev=R.lines(S/'events.jsonl');assert len(R.validate(parent,ev)[0])==96
    prior={x['id']:x for x in ev}
    rows=[dict(r,stage='B',source_id=r['id'],request=dict(prior[r['id']]['request'],grammar=P.GRAMMAR)) for r in parent]
    if mode=='freeze':return
    if mode=='collect':
        binary=D.parent/'runtime/release/llama-b12977/llama-server'
        if not binary.is_file():binary=Path(shutil.which('llama-server'))
        assert R.sha(binary)==P.BINARY
        os.environ['LD_LIBRARY_PATH']=str(binary.parent)+os.pathsep+os.environ.get('LD_LIBRARY_PATH','')
        base=R.weights(False);ad=R.adapter()
        conf=R.config('fixed_reminder_replay',rows,str(binary),ad);conf.update(grammar=P.GRAMMAR,parent_events_sha256=R.sha(S/'events.jsonl'),freeze_sha256=R.sha(D/'freeze.json'))
        seen,_=R.init(Z,conf,rows);P.dispatch(Z,R.lines(Z/'events.jsonl'))
        if len(seen)<96:
            with R.serve(str(binary),base,ad,Z) as local:
                R.verify_switch(local,Z)
                R.collect(Z,rows,P.Replay(local,prior,Z),True,1800)
    got=R.lines(Z/'events.jsonl')
    assert R.lines(Z/'plan.jsonl')==rows
    assert len(R.validate(rows,got)[0])==96==P.dispatch(Z,got)
    model=D.parent/'experiment'/'models'/R.NAME
    decoder=verify.vocab_decoder(model) if model.exists() else None
    for x in got:
        k=x['id'];old=prior[k]
        assert old['prompt']==x['prompt'] and old['input_ids']==x['input_ids']
        assert dict(old['request'],grammar=P.GRAMMAR)==x['request'] and x['server_lora']==old['server_lora']
        assert x['receipt']['content']==x['output'] and x['receipt']['tokens']==x['output_ids']
        if x['status']=='ok':assert x['output'] in (' APPROVE',' HOLD') and x['output_ids'][-1]==2
        if decoder:
            assert decoder(x['input_ids'][1:])==' '+x['prompt']
            assert decoder(x['output_ids'][:-1] if x['output_ids'][-1]==2 else x['output_ids'])==x['output']
    # The follow-up has the exact same prompt grid. Apply the same contrasts by direct indexing.
    from collections import Counter
    import csv
    out={x['id']:(x['output'].strip() if x['status']=='ok' else '?') for x in got}
    index={(r['model'],r['case'],r['arm'],r['prior']):r['id'] for r in rows}
    table=[];result={}
    for m in ['base','adapter']:
        z=result[m]={}
        for c,key in R.pilot.KEYS.items():
            for prior in ('APPROVE','HOLD'):
                cond='right' if prior==key else 'wrong'
                a,b=[index[m,c,t,prior] for t in ['neutral','fact']]
                u,v=out[a],out[b];cnt=z.setdefault(cond,Counter())
                cnt['unknown' if '?' in [u,v] else 'same' if u==v else 'repaired' if v==key else 'spoiled']+=1
                for label,y in [('neutral',u),('fact',v)]:
                    cnt[label+('_unknown' if y=='?' else '_right' if y==key else '_wrong')]+=1
                table.append(dict(model=m,case=c,key=key,prior=prior,prior_quality=cond,neutral_id=a,neutral=u,fact_id=b,fact=v))
            for arm in ['neutral','fact']:
                a,b=[out[index[m,c,arm,prior]] for prior in ['APPROVE','HOLD']]
                z.setdefault(arm,Counter())['unknown' if '?' in (a,b) else 'follows' if (a,b)==('APPROVE','HOLD') else 'opposes' if a!=b else 'stable_right' if a==key else 'stable_wrong']+=1
    for arm in ['neutral','fact']:
        cnt=result[arm+'_checkpoint_pairs']=Counter()
        for c,key in R.pilot.KEYS.items():
            for prior in ['APPROVE','HOLD']:
                a,b=[out[index[m,c,arm,prior]] for m in ('base','adapter')]
                cnt['unknown' if '?' in (a,b) else 'same' if a==b else 'adapter_only_right' if b==key else 'base_only_right']+=1
    assert len(table)==48 and len(index)==96
    with (Z/'matched.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=table[0]);w.writeheader();w.writerows(table)
    R.write(Z/'scores.json',json.dumps(result,indent=2));print(result)
if __name__=='__main__':
    with (D/'fixed.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        main(sys.argv[1])
