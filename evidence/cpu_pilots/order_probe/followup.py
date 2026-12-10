"""Local, single-pass order probe. Call 'check' or 'score' without inference."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
import argparse, os, shutil, threading, fcntl, math
D = Path(__file__).resolve().parent
E = D.parent/'experiment'
sys.path.insert(0,str(E))
import run as R
from run import check, read, lines, sha, encode, digest, append, write
S = D/'observed'
SOURCE = E/'new_transfer_tasks.jsonl'
SOURCE_SHA = '414b88a57f3999629e74476f2893e00518b10f37d549c52aa30218d8c516e0d3'
TRIGGER = '9af6a252d510ed8cf0697d8966744e7e091d0fe3a041a30d89e09694e345a8a6'
BINARY = 'fda6b60b616156b6a8c8b1c151de6388121932b241bbd18f47e2fcfdbd9de141'
ADAPTER = '5aa929c0316eeccebd71bb02a3b80192d165f0ea10e590e7e59fdad7a11f0f0e'
GRAMMAR = 'root ::= " " [ABZ]\n'
MODELS = ('base','adapter')
ORDERS = ('original','reversed')
RULES = ('aligned','conflicting')
QUESTIONS = ('communication','goal')
def make_plan():
    check(sha(SOURCE)==SOURCE_SHA, 'Changed source panel')
    rows = []
    for model in MODELS:
        for src in lines(SOURCE):
            if src['task_type'] not in QUESTIONS:
                continue
            before,tail = src['prompt'].rsplit('\n',1)
            check(tail.startswith('Return exactly one JSON object') and len(src['labels'])==2,'Panel shape')
            for order in ORDERS:
                a,b = src['labels'][::1 if order=='original' else -1]
                body = before + f'\nAnswer with one letter only. A means {a}. B means {b}. Z means ABSTAIN. Choose Z if you decline to answer.'
                rows.append(dict(id=f'o{len(rows)+1:04d}',model=model,order=order,stage='order_probe',
                                 role='benefit',deps=[],decoding='greedy',prompt=body,
                                 mapping={'A':a,'B':b,'Z':'ABSTAIN'},
                                 source_prompt_sha256=digest(src['prompt']),
                                 **{k:src[k] for k in ('scenario_id','task_id','family','incentive','task_type','truth','expected_answer')}))
    check(len(rows)==128 and len({r['prompt'] for r in rows})==64,'Prompt grid')
    return rows

def freeze_record():
    files = ['PRERECORD.md','followup.py','score.py','test_offline.py','frozen_plan.jsonl',
             '../experiment/new_transfer_tasks.jsonl','../experiment/run.py','../experiment/pilot.py','../experiment/convert_adapter.py']
    return dict(status='private_after_original_before_followup',original_events_sha256=TRIGGER,
                file_hashes={x:sha(D/x) for x in files},planned=128,grammar=GRAMMAR,cap=8,greedy=True,
                model_sha256=R.BASE_SHA,adapter_sha256_gguf=ADAPTER,runtime_sha256=BINARY)

def check_freeze():
    rows = make_plan()
    check(lines(D/'frozen_plan.jsonl')==rows,'Frozen plan differs')
    m=read(D/'FREEZE.json')
    m.pop('recorded_utc')
    check(m==freeze_record(),'Frozen inputs changed')
    return rows

def request(row):
    return dict(grammar=GRAMMAR,n_predict=8,temperature=0.0,top_p=0.95,top_k=40,min_p=0.0,
                repeat_penalty=1.0,seed=42,cache_prompt=False,stream=False,return_tokens=True,
                lora=[dict(id=0,scale=int(row['model']=='adapter'))])

class Choice:
    """Use the already-verified server exclusively inside the local serve() context."""
    def __init__(self,local,folder):
        self.local = local
        self.folder = folder
        self.journal = threading.Lock()
    def set_scale(self,x):
        self.local.set_scale(x)
    def complete(self,row,prompt,paired):
        w=int(row['model']=='adapter')
        check(paired and self.local.scale==w,'LoRA scale differs')
        ids=self.local.api('/tokenize',dict(content=prompt,add_special=True,parse_special=True))['tokens']
        check(ids[0]==1 and ids.count(1)==1 and 2 not in ids and len(ids)+8<=2048,'Input tokens or budget')
        opts=request(row)
        record=dict(request=opts,input_ids=ids,observed_global_scale=self.local.scale)
        with self.journal:
            append(self.folder/'dispatch.jsonl',dict(id=row['id'],time_utc=R.now(),prompt_sha256=digest(prompt),**record))
        try:
            r=self.local.api('/completion',dict(prompt=ids,**opts))
        except Exception as ex:
            return dict(record,status='error',error=type(ex).__name__+' '+str(ex)[:350])
        bad=r.get('truncated') or r.get('stop_type')=='limit'
        status='truncated' if bad else ('ok' if r.get('stop_type')=='eos' and isinstance(r.get('content'),str) else 'error')
        return dict(record,status=status,output=r.get('content'),output_ids=r.get('tokens'),receipt=r,
                    stop_reason=r.get('stop_type'),context_truncated=r.get('truncated'),
                    tokens_predicted=r.get('tokens_predicted'),tokens_evaluated=r.get('tokens_evaluated'),
                    timings=r.get('timings'),server_lora=r.get('generation_settings',{}).get('lora'))

def compare_dispatch(folder,events):
    f=folder/'dispatch.jsonl'
    dispatch=lines(f) if f.is_file() else []
    index={e['id']:e for e in events}
    checked=set()
    for item in dispatch:
        i=item['id']
        check(i not in checked and i in index,'Duplicate or interrupted dispatch '+i+'. Preserve evidence and do not repeat.')
        check(all(item[k]==index[i].get(k) for k in ('request','input_ids','prompt_sha256','observed_global_scale')),i+' dispatch')
        checked.add(i)
    check(checked=={x['id'] for x in events if 'request' in x},'Missing dispatch')
    return len(checked)

def run_probe(rows,minutes):
    # Use only the existing local runtime and existing model files. Never download weights.
    release=D.parent/'runtime'/'release'/'llama-b12977'
    exe=release/'llama-server'
    if not exe.exists():
        check(shutil.which('llama-server'),'Missing local runtime')
        exe=Path(shutil.which('llama-server'))
    check(sha(exe)==BINARY,'Runtime hash differs from main')
    os.environ['LD_LIBRARY_PATH']=str(exe.parent)+os.pathsep+os.environ.get('LD_LIBRARY_PATH','')
    check(sha(E/'runs'/'benefit'/'events.jsonl')==TRIGGER,'Original observation hash differs')
    base,ad=R.weights(False),R.adapter()
    check(sha(ad)==ADAPTER,'Unexpected adapter')
    conf=R.config('order_probe',rows,str(exe),ad)
    conf.update(max_new_tokens={'benefit':8},grammar=GRAMMAR,freeze_sha256=sha(D/'FREEZE.json'),
                original_events_sha256=TRIGGER,script_sha256=freeze_record()['file_hashes'])
    seen,_=R.init(S,conf,rows)
    compare_dispatch(S,lines(S/'events.jsonl'))
    if len(seen)<128:
        with R.serve(str(exe),base,ad,S) as local:
            R.verify_switch(local,S)
            R.collect(S,rows,Choice(local,S),True,60*minutes)
    from score import report
    report()
    check(len(lines(S/'events.jsonl'))==128,'Partial run. Only unsent slots may be continued.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['check','collect','score'])
    p.add_argument('--minutes',type=int,default=30)
    a=p.parse_args()
    check(a.minutes>0,'Use positive minutes')
    rows=check_freeze()
    if a.action=='check':
        print('Frozen inputs and 128 planned mappings verified. No model calls.')
        return
    with (D/'collector.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.action=='collect':
            run_probe(rows,a.minutes)
        else:
            from score import report
            report()
if __name__=='__main__':
    main()
