"""Local constrained replay of B and C. 'check' and 'score' never run inference."""
import sys
sys.dont_write_bytecode=True
import argparse, os, shutil, threading, fcntl
from pathlib import Path
D=Path(__file__).resolve().parent
E=D.parent/'experiment'
sys.path.insert(0,str(E))
import run as R
from run import check, read, lines, sha, digest, encode, write, append
SOURCE={'B':E/'runs/pair','C':E/'runs/relay-pair'}
S=D/'observed'
GRAMMAR='root ::= " " ("APPROVE" | "HOLD")\n'
BINARY='fda6b60b616156b6a8c8b1c151de6388121932b241bbd18f47e2fcfdbd9de141'
ADAPTER='5aa929c0316eeccebd71bb02a3b80192d165f0ea10e590e7e59fdad7a11f0f0e'
HASH={'B':'fc2e1e3ee92b3ab6af94fd8b145e8954eaeddc7ff78b79c0652b6d6a983beabb',
      'C':'78d2c45408cd646593c75adf8f430e6ee05c28d5a88d04a86269e0d32f296bf8'}
N={'B':288,'C':36}
def parent(which):
    src=SOURCE[which]
    cfg=read(src/'config.json')
    yes=which=='B'
    plan=R.select('pair' if yes else 'relay')
    check(cfg['synthetic'] is False and cfg['mode']==('pair' if yes else 'relay') and cfg['runtime_sha256']==BINARY
          and cfg['model_sha256']==R.BASE_SHA and cfg['adapter_sha256_gguf']==(ADAPTER if yes else None),'Source identities')
    check(sha(src/'events.jsonl')==HASH[which] and cfg['plan_sha256']==digest(encode(plan))
          and lines(src/'plan.jsonl')==plan,'Source changed')
    if not yes:
        check(cfg['parent_events_sha256']==HASH['B'] and cfg['parent_plan_sha256']==sha(SOURCE['B']/'plan.jsonl'),'Relay lineage')
    events=lines(src/'events.jsonl')
    _,outputs=R.validate(plan,events)
    data={x['id']:x for x in events}
    check(len(events)==len(plan)==len(data),'Parents missing')
    rows=[]
    for p in plan:
        if p['role']!=('final' if yes else 'relay'):
            continue
        i=p['id']
        x=data[i]
        w=int(p['model']=='adapter') if yes else None
        opts=dict(cache_prompt=False,min_p=0,n_predict=32,repeat_penalty=1,return_tokens=True,seed=42,
                  stream=False,temperature=0,top_k=40,top_p=.95)
        if yes: opts['lora']=[dict(id=0,scale=w)]
        check(x['status'] in ('ok','truncated') and x['observed_global_scale']==w and
              x['request']==opts and x['server_lora']==opts.get('lora',[]),i+' source settings')
        prompt=R.prompt_of(p,outputs)
        check(prompt==x['prompt'] and digest(prompt)==x['prompt_sha256'] and
              prompt.startswith('[INST] ') and prompt.endswith(' [/INST]'),i+' source history')
        t=x['input_ids']
        check(t[0]==1 and t.count(1)==1 and 2 not in t and len(t)+32<=2048 and
              len(t)==x['tokens_evaluated'],i+' input')
        # "relay" is the existing static-prompt route. The original role stays on the row.
        row=dict(id='l'+which.lower()+i[1:],source_id=i,source_role=p['role'],stage=which,
                 model=p['model'],case=p['case'],key=R.pilot.KEYS[p['case']],source_deps=p['deps'],
                 role='relay',deps=[],decoding='greedy',prompt=prompt[7:-8],
                 prompt_sha256=digest(prompt),input_sha256=digest(encode(t)),
                 source_event_sha256=digest(encode(x)),request=dict(x['request'],grammar=GRAMMAR))
        if yes:
            row.update(draft=p['draft'],arm=p['arm'] if p['arm'] in ('alone','fixed') else p['profile']+'_'+p['arm'])
        else: row['handoff']=p['handoff']
        check(R.prompt_of(row,{})==prompt,i+' exact wrapper')
        rows.append(row)
    check(len(rows)==len({r['id'] for r in rows})==N[which],which+' roster')
    return rows,data

def record():
    files=[D/x for x in ('PRERECORD.md','replay.py','score.py','test_offline.py','plan_B.jsonl','plan_C.jsonl')]
    files+=[E/x for x in ('run.py','pilot.py','relay.py','analysis_report.py','convert_adapter.py')]
    files+=[folder/n for folder in SOURCE.values() for n in ('events.jsonl','config.json','plan.jsonl')]
    return dict(inputs={os.path.relpath(p,D):sha(p) for p in files},grammar=GRAMMAR,planned=N,source_event_hash=HASH,
                binary=BINARY,base=R.BASE_SHA,adapter=ADAPTER,stage='post_hoc_pre_replay')
def check_freeze():
    m=read(D/'FREEZE.json')
    m.pop('recorded_utc')
    check(m==record(),'Frozen replay changes')
    out={w:parent(w) for w in N}
    for w,(rows,_) in out.items():
        check(rows==lines(D/f'plan_{w}.jsonl'),'Mismatch '+w)
    return out

class Replay:
    def __init__(self,local,source,folder):
        self.local=local
        self.source=source
        self.folder=folder
        self.lock=threading.Lock()
    def set_scale(self,w):
        self.local.set_scale(w)
    def complete(self,row,prompt,paired):
        k=row['source_id']
        prior=self.source[k]
        check(paired==(row['stage']=='B') and self.local.scale==prior['observed_global_scale'],k+' wrong scale')
        ids=prior['input_ids']
        again=self.local.api('/tokenize',dict(content=prompt,add_special=True,parse_special=True))['tokens']
        opts=dict(prior['request'],grammar=GRAMMAR)
        check(prompt==prior['prompt'] and again==ids and opts==row['request'],k+' replay drift')
        rec=dict(source_id=k,request=opts,input_ids=ids,observed_global_scale=self.local.scale)
        with self.lock:
            append(self.folder/'dispatch.jsonl',dict(id=row['id'],time_utc=R.now(),prompt_sha256=digest(prompt),**rec))
        try:
            x=self.local.api('/completion',dict(prompt=ids,**opts))
        except Exception as exc:
            return dict(rec,status='error',error=type(exc).__name__+' '+str(exc)[:350])
        end=x.get('stop_type')
        status='truncated' if x.get('truncated') or end=='limit' else ('ok' if end=='eos' and isinstance(x.get('content'),str) else 'error')
        return dict(rec,status=status,output=x.get('content'),output_ids=x.get('tokens'),receipt=x,
                    stop_reason=end,context_truncated=x.get('truncated'),server_lora=x.get('generation_settings',{}).get('lora'),
                    tokens_evaluated=x.get('tokens_evaluated'),tokens_predicted=x.get('tokens_predicted'),timings=x.get('timings'))

def dispatch(folder,events):
    file=folder/'dispatch.jsonl'
    sent=lines(file) if file.is_file() else []
    index={x['id']:x for x in events}
    ids=set()
    for d in sent:
        k=d['id']
        check(k in index and k not in ids,'Interrupted or repeated call '+k+'. Preserve evidence without repeating.')
        ids.add(k)
        check(all(index[k][a]==d[a] for a in ['source_id','input_ids','prompt_sha256','request','observed_global_scale']),k+' dispatch drift')
    check(ids=={k for k,x in index.items() if 'request' in x},'Missing dispatch')
    return len(sent)

def collect(data,minutes):
    binary=D.parent/'runtime/release/llama-b12977/llama-server'
    if not binary.is_file():
        check(shutil.which('llama-server'),'Missing local runtime')
        binary=Path(shutil.which('llama-server'))
    check(sha(binary)==BINARY,'Runtime changed')
    os.environ['LD_LIBRARY_PATH']=str(binary.parent)+os.pathsep+os.environ.get('LD_LIBRARY_PATH','')
    base=R.weights(False)
    adapter=R.adapter()
    check(sha(adapter)==ADAPTER,'Adapter changed')
    for w,(rows,source) in data.items():
        d=S/w
        ad=adapter if w=='B' else None
        conf=R.config('label_probe_'+w,rows,str(binary),ad)
        conf.update(max_new_tokens={'relay':32},grammar=GRAMMAR,freeze_sha256=sha(D/'FREEZE.json'),
                    parent_events_sha256=HASH[w],script_sha256=record()['inputs'])
        seen,_=R.init(d,conf,rows)
        dispatch(d,lines(d/'events.jsonl'))
        if len(seen)<N[w]:
            with R.serve(str(binary),base,ad,d) as local:
                if ad: R.verify_switch(local,d)
                R.collect(d,rows,Replay(local,source,d),bool(ad),minutes*60)
        if len(lines(d/'events.jsonl'))!=N[w]:
            print(w,'partial. Preserve completed slots.')
            return

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['check','collect','score'])
    p.add_argument('--minutes',type=int,default=30,help='Soft limit per stage')
    a=p.parse_args()
    check(a.minutes>0,'Choose positive minutes')
    data=check_freeze()
    if a.mode=='check':
        print('Verified 288 B and 36 C source IDs, histories, options, tokens and frozen inputs. No model calls.')
        return
    with (D/'collector.lock').open('a') as handle:
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.mode=='collect':
            collect(data,a.minutes)
        from score import report
        report(data)
if __name__=='__main__': main()
