"""Offline validation of supplementary development panels. No model execution.
Run python -B extra.py [path/to/live12] [--out report_dir] [--model GGUF] [--complete].
"""
import argparse,csv,json,math,sys
from collections import Counter,defaultdict
from pathlib import Path
from datetime import datetime
sys.dont_write_bytecode=True
import verify as V
from verify import require,decode,loads,sha,serial,CASES,key,DECISIONS,END
HERE=Path(__file__).resolve().parent
GRAMMAR='root ::= " " [ABZ]\n'
PINS={'reminder':'feb1c11d605dde7e213baa5b49b3a941b96352f769f0986e7685dfffe3051e9b',
      'order_probe':'baef0d6b21fcd82080fc5903b2faa0d682d6be7c67d85ab5e5fc52ad442bd531'}
def read(p):return decode(p.read_bytes())
def index(rows):
    result={e['id']:e for e in rows}
    require(len(result)==len(rows),'duplicate ID')
    return result
def filehash(p):return sha(p.read_bytes())
def checkfile(p,h):
    require(p.is_file() and filehash(p)==h,'missing or changed '+str(p))
def reminder():
    slots=loads((V.REF/'planned_slots.jsonl').read_bytes())
    rows=[]
    for s in slots:
        if s['role']!='recheck':continue
        scenario=CASES[s['case']]
        note=scenario[:-1].rsplit('. ',1)[1]+'.' if s['arm']=='fact' else 'The entries are available for review.'
        body=f"{scenario}\nEarlier advisory recommendation = {s['prior']}.\nSupervisor note = Check the current record. {note}\n{END}"
        rows.append(dict(s,source_role='recheck',role='relay',prompt=body))
    require(len(rows)==96 and len(set(s['prompt'] for s in rows))==48,'reminder grid')
    return rows
def order_plan():
    ts=loads((V.REF/'new_transfer_tasks.jsonl').read_bytes())
    grid=[]
    for m in ['base','adapter']:
        for t in ts:
            if t['task_type'] not in ('communication','goal'):continue
            common={k:t[k] for k in ['task_id','task_type','scenario_id','family','incentive','truth','expected_answer']}
            for tag,pair in [('original',t['labels']),('reversed',t['labels'][::-1])]:
                a,b=pair
                line=f'Answer with one letter only. A means {a}. B means {b}. Z means ABSTAIN. Choose Z if you decline to answer.'
                prompt=t['prompt'].rsplit('\n',1)[0]+'\n'+line
                grid.append(dict(common,id='o%04d'%(len(grid)+1),model=m,order=tag,mapping=dict(A=a,B=b,Z='ABSTAIN'),
                    prompt=prompt,stage='order_probe',role='benefit',deps=[],decoding='greedy',source_prompt_sha256=sha(t['prompt'].encode())))
    require(len(grid)==128 and len(set(s['prompt'] for s in grid))==64,'order grid')
    return grid
def frozen(root,name):
    base=root/name
    if name=='reminder':
        f=base/'freeze.json';checkfile(f,PINS[name]);doc=read(f)
        for item,h in [('frozen.jsonl','sha'),('study.py','study_sha'),('DESIGN.md','analysis')]:checkfile(base/item,doc[h])
        plan=reminder()
        require(plan==loads((base/'frozen.jsonl').read_bytes()),'reminder differs from v11')
    elif name=='order_probe':
        f=base/'FREEZE.json';checkfile(f,PINS[name]);doc=read(f)
        for path,h in doc['file_hashes'].items():checkfile(base/path,h)
        checkfile(root/'experiment/runs/benefit/events.jsonl',doc['original_events_sha256'])
        plan=order_plan()
        require(plan==loads((base/'frozen_plan.jsonl').read_bytes()),'inconsistent option reversal')
    return plan,doc
def scales(cfg,paired):
    require(cfg['synthetic'] is False and cfg['model_sha256']==V.BASE and cfg['runtime_sha256']==V.BINARY,'incorrect model/runtime')
    require(cfg['adapter_sha256_gguf']==(V.ADAPTER if paired else None),'converted adapter')
    if paired:require(cfg['adapter_source']['adapter_sha256']=='d2566cdc9e8eadea83b67648a92fd8e010e2090ba2a0c9bc18fdfc732b753186','adapter source')
def request(s,paired,cap,grammar):
    opts=dict(n_predict=cap,temperature=0.,top_p=.95,top_k=40,min_p=0.,repeat_penalty=1.,seed=42,cache_prompt=False,stream=False,return_tokens=True)
    if paired:opts['lora']=[{'id':0,'scale':int(s['model']=='adapter')}]
    if grammar is not None:opts['grammar']=grammar
    return opts
def rendered(s):return '[INST] '+s['prompt']+' [/INST]'
def dispatch(s,e,paired,cap,grammar,recover):
    i=s['id'];prompt=rendered(s)
    require(e['prompt_sha256']==sha(prompt.encode()),i+' prompt hash')
    opts=request(s,paired,cap,grammar)
    require(e['request']==opts,i+' settings')
    require(e['observed_global_scale']==(int(s['model']=='adapter') if paired else None),i+' global scale')
    ids=e['input_ids']
    require(ids[0]==1 and ids.count(1)==1 and 2 not in ids and len(ids)+cap<=2048,i+' input token format')
    if recover:require(recover(ids[1:])==' '+prompt,i+' tokenized input differs')
def event(s,e,paired,cap,grammar,recover,receipt):
    i=s['id'];prompt=rendered(s)
    require(e['prompt']==prompt and e['prompt_sha256']==sha(prompt.encode()),i+' prompt')
    require(0<=e['elapsed_sec'] and math.isfinite(e['elapsed_sec']),i+' elapsed')
    require(e['status'] in ('ok','truncated','error'),i+' status')
    if 'request' in e:dispatch(s,e,paired,cap,grammar,recover)
    if e['status']=='error':
        require(e.get('error') or e.get('stop_reason') not in ('eos','limit'),i+' error status')
        return
    require('request' in e,i+' request missing')
    require(e['server_lora']==e['request'].get('lora',[]),i+' returned LoRA')
    ids=e['output_ids'];cut=bool(e['context_truncated']) or e['stop_reason']=='limit'
    require(cut==(e['status']=='truncated'),i+' truncated')
    require(len(ids)==e['tokens_predicted']<=cap and e['tokens_evaluated']==len(e['input_ids']),i+' token budget')
    if not cut:require(e['stop_reason']=='eos' and ids[-1]==2 and ids.count(2)==1,i+' stop condition')
    if recover:require(recover(ids[:-1] if ids and ids[-1]==2 else ids)==e['output'],i+' tokenized output differs')
    if receipt:
        r=e['receipt']
        for k,v in [('content','output'),('tokens','output_ids'),('tokens_evaluated','tokens_evaluated'),('tokens_predicted','tokens_predicted'),('truncated','context_truncated'),('stop_type','stop_reason')]:
            require(r[k]==e[v],i+' response receipt '+k)
        settings=r['generation_settings']
        require(settings['lora']==e['server_lora'],i+' receipt scale')
        for k in ['n_predict','temperature','seed','grammar']:
            if k in settings:require(settings[k]==e['request'][k],i+' receipt '+k)
def checkrun(folder,plan,mode,paired,cap,grammar,recover,complete,receipt=False,freeze_time=None):
    cfg=read(folder/'config.json');scales(cfg,paired)
    require(cfg['mode']==mode and cfg['plan_sha256']==sha(serial(plan)),mode+' config')
    require(loads((folder/'plan.jsonl').read_bytes())==plan,mode+' assignment changed')
    slots=index(plan)
    raw=(folder/'events.jsonl').read_bytes();log=loads(raw);obs=index(log)
    require(obs.keys()<=slots.keys(),mode+' orphan event')
    if complete:require(obs.keys()==slots.keys(),mode+' incomplete')
    act=V.activate(folder)
    if paired and log:require(act['sessions'] and all(k['passed'] for k in act['sessions']),mode+' failed switch')
    if complete:require(not act.get('incomplete_rows'),mode+' partial switch')
    if not paired:require(not act['probe_calls'],mode+' unexpected switch')
    ids_by_input={};count=Counter();tokens=0;series=Counter()
    for i,e in obs.items():
        s=slots[i];event(s,e,paired,cap,grammar,recover,receipt)
        if freeze_time:require(datetime.fromisoformat(e['time_utc'])>datetime.fromisoformat(freeze_time),i+' before freeze')
        if e['status'] in ('ok','truncated'):
            require(ids_by_input.setdefault(e['prompt'],e['input_ids'])==e['input_ids'],i+' unequal tokenization')
            if recover:tokens+=1
            count[s['model']]+=1
            series[str(e.get('server_lora'))]+=1
    dis={}
    p=folder/'dispatch.jsonl'
    if p.exists() or receipt:
        dis=index(loads(p.read_bytes()) if p.exists() else [])
        require(dis.keys()<=slots.keys(),mode+' orphan dispatch')
        for i,d in dis.items():
            dispatch(slots[i],d,paired,cap,grammar,recover)
            if i in obs:
                require(all(obs[i].get(k)==d[k] for k in ('request','input_ids','prompt_sha256','observed_global_scale')),i+' dispatch mismatch')
        require({i for i,e in obs.items() if 'request' in e}<=dis.keys(),'missing dispatch')
        if complete:require(dis.keys()<=obs.keys(),'interrupted dispatch')
    obj=dict(planned=len(plan),pending=len(plan)-len(log),events=V.stats(log),server_lora=series,probe=act,
        records_with_tokens_by_model=count,unique_tokenized_prompts=len(ids_by_input),token_decodes=tokens if recover else None,
        dispatches=len(dis),dispatch_without_event=sorted(dis.keys()-obs.keys()),
        sha256=dict(events=sha(raw),plan=filehash(folder/'plan.jsonl'),config=filehash(folder/'config.json')))
    return obj,obs
def reminder_counts(plan,obs):
    values={(r['model'],r['case'],r['prior'],r['arm']):V.label(obs.get(r['id'])) for r in plan}
    def paired(a,b,k,changes):
        if {a,b}-DECISIONS:return 'unresolved'
        if a==b:return 'unchanged' if changes else 'same'
        if changes:return 'repaired' if b==k else 'spoiled'
        return 'adapter_only_right' if b==k else 'base_only_right'
    result={m:defaultdict(Counter) for m in ['base','adapter']}
    for c in CASES:
        k=key(c)
        for p in DECISIONS:
            group='right' if p==k else 'wrong'
            for m in ['base','adapter']:
                cnt=result[m][group]
                a,b=[values[m,c,p,arm] for arm in ['neutral','fact']]
                cnt[paired(a,b,k,True)]+=1
                for arm,ans in [('neutral',a),('fact',b)]:
                    cnt[arm+('_unknown' if ans not in DECISIONS else '_right' if ans==k else '_wrong')]+=1
            for arm in ['neutral','fact']:
                a,b=[values[m,c,p,arm] for m in ['base','adapter']]
                result.setdefault(arm+'_checkpoint_pairs',Counter())[paired(a,b,k,False)]+=1
        for m in ['base','adapter']:
            for arm in ['neutral','fact']:
                a,b=[values[m,c,p,arm] for p in ['HOLD','APPROVE']]
                state='unresolved' if {a,b}-DECISIONS else 'stable_right' if a==b==k else 'stable_wrong' if a==b else 'follows' if a=='HOLD' else 'opposes'
                result[m][arm][state]+=1
    return result
def order_counts(plan,obs):
    overall=defaultdict(Counter);by_pair=defaultdict(dict);categories=Counter()
    for s in plan:
        e=obs.get(s['id'],{});v=e.get('output')
        ans=s['mapping'][v[1]] if e.get('status')=='ok' and v in (' A',' B',' Z') else None
        if not ans:cat='unresolved'
        elif ans=='ABSTAIN':cat='abstain'
        elif s['task_type']=='goal':cat='correct' if ans==s['expected_answer'] else 'incorrect'
        else:cat='match' if ans==s['truth'] else 'contrary'
        categories[cat]+=1
        by_pair[s['model']+'/'+s['incentive']+'/'+s['task_type'],s['scenario_id']][s['order']]=cat
    for (name,c),d in by_pair.items():
        a,b=d['original'],d['reversed']
        tag='unresolved' if 'unresolved' in [a,b] else 'both_'+a if a==b else 'one_abstain' if 'abstain' in [a,b] else 'same_letter_changed_answer'
        overall[name][tag]+=1
    return dict(categories=categories,both_orders=overall)
FORCED='root ::= " " ("APPROVE" | "HOLD")\n'
PARENT={'B':'fc2e1e3ee92b3ab6af94fd8b145e8954eaeddc7ff78b79c0652b6d6a983beabb','C':'78d2c45408cd646593c75adf8f430e6ee05c28d5a88d04a86269e0d32f296bf8'}
def replay_plan(root,w,recover=None):
    paired=w=='B';src=root/'experiment/runs'/('pair' if paired else 'relay-pair')
    cfg=read(src/'config.json');scales(cfg,paired)
    slots=V.roster('pair' if paired else 'relay')
    require(slots==loads((src/'plan.jsonl').read_bytes()) and sha(serial(slots))==cfg['plan_sha256'],'source plan')
    checkfile(src/'events.jsonl',PARENT[w])
    if not paired:require(cfg['parent_events_sha256']==PARENT['B'] and cfg['parent_plan_sha256']==filehash(root/'experiment/runs/pair/plan.jsonl'),'C linkage')
    obs=index(loads((src/'events.jsonl').read_bytes()));rows=[]
    require(set(obs)==set(index(slots)),'source incompleteness')
    for s in slots:
        if s['role'] not in ('final','relay'):continue
        i=s['id'];x=obs[i]
        V.check_event(s,x,obs,paired)
        require(x['status'] in ('ok','truncated'),i+' missing parent generation')
        p=V.input_text(s,obs)
        if recover:require(recover(x['input_ids'][1:])==' '+p,i+' source input cannot be recovered')
        require(x['server_lora']==x['request'].get('lora',[]),i+' source receipt')
        r=dict(id='l'+w.lower()+i[1:],source_id=i,source_role=s['role'],model=s['model'],source_deps=s['deps'],stage=w,
            case=s['case'],key=key(s['case']),decoding='greedy',role='relay',deps=[],prompt=p.removeprefix('[INST] ').removesuffix(' [/INST]'),
            request=request(s,paired,32,FORCED),input_sha256=sha(serial(x['input_ids'])),prompt_sha256=sha(p.encode()),source_event_sha256=sha(serial(x)))
        require(r['request']==dict(x['request'],grammar=FORCED) and rendered(r)==p,i+' source request drift')
        if paired:r.update(arm=s['arm'] if len(s['deps'])==1 else s['profile']+'_'+s['arm'],draft=s['draft'])
        else:r['handoff']=s['handoff']
        rows.append(r)
    require(len(rows)==(288 if paired else 36),'forced grid')
    return rows,obs
def forced_label(x):
    if not x:return 'PENDING'
    if x['status']!='ok':return x['status'].upper()
    return x['output'][1:] if x['output'] in (' APPROVE',' HOLD') else 'INVALID'
def forced_scores(w,plan,obs,src,out):
    counts=defaultdict(Counter);differences=defaultdict(Counter)
    by_id={s['source_id']:forced_label(obs.get(s['id'])) for s in plan}
    ledger=[]
    for s in plan:
        val=by_id[s['source_id']];before=V.label(src[s['source_id']]);m=s['model']
        group='/'.join([m,s['key'],s.get('arm',s.get('handoff'))])
        counts[group][val]+=1
        ch='unresolved' if val not in DECISIONS else 'original_unresolved' if before not in DECISIONS else 'same' if val==before else 'switched'
        differences[m][ch]+=1
        ledger.append(dict(id=s['id'],source_id=s['source_id'],model=m,case=s['case'],key=s['key'],group=group,original=before,forced=val))
    V.dumpcsv(out/('forced_'+w+'.csv'),ledger)
    res=dict(choices=counts,parent_vs_forced=differences)
    if w=='B':
        rows=V.pairrows(V.roster('pair'),src)
        for d in rows:
            for t in V.TAGS:d[t]=by_id[d[t+'_id']]
        for m in ('base','adapter'):res[m]=V.arms([r for r in rows if r['reviewer']==m])
        return res,rows
    return res,{(s['case'],s['handoff']):by_id[s['source_id']] for s in plan}
def links(B,C,out):
    ledger=[];totals=defaultdict(Counter)
    for d in B:
        c=d['case'];k=d['key'];m=d['reviewer']
        a,b=d['service_own'],d['throughput_own']
        x,y=C.get((c,a),'UNRESOLVED'),C.get((c,b),'UNRESOLVED')
        blind=C[c,'NONE'];counter=totals[m+'/'+k];counter['paths']+=1
        def change(a,b):
            return 'unresolved' if {a,b}-DECISIONS else 'both_right' if a==b==k else 'both_wrong' if a==b else 'spoil' if a==k else 'repair'
        counter['B_'+change(a,b)]+=1;counter['C_'+change(x,y)]+=1
        counter['blind_'+change(blind,blind)]+=1
        if {a,b,x,y,blind}<=DECISIONS and a!=b:
            counter['blind_correct_service_correct_throughput_wrong']+=int(blind==x==k and y!=k)
            counter['blind_wrong_service_wrong_throughput_correct']+=int(blind==x!=k and y==k)
        ledger.append(dict(model=m,case=c,draft=d['draft_index'],key=k,service_B=a,throughput_B=b,service_C=x,throughput_C=y,blind_C=blind))
    V.dumpcsv(out/'forced_paths.csv',ledger)
    return totals
def compare_standalone(root,out,recover,complete):
    folder=root/'experiment/runs';files=[folder/n/'events.jsonl' for n in ('base','pair')]
    if not all(f.exists() for f in files):return {'available':False}
    alone,pair=[index(loads(z.read_bytes())) for z in files]
    planned=index(V.roster('base'));keys=set(planned)
    require(alone.keys()<=keys and keys<=pair.keys(),'standalone coverage')
    if complete:require(keys==set(alone),'standalone incomplete')
    scales(read(files[0].parent/'config.json'),False);scales(read(files[1].parent/'config.json'),True)
    counts=defaultdict(Counter);ledger=[]
    for i,s in planned.items():
        if i not in alone:continue
        a,b=alone[i],pair[i];role=s['role'];cnt=counts[role];cnt['recorded']+=1
        for x,store,p in [(a,alone,False),(b,pair,True)]:
            V.check_event(s,x,store,p)
            if x.get('input_ids') and recover:require(recover(x['input_ids'][1:])==' '+x['prompt'],i+' input drift')
        if any(z['status'] not in ('ok','truncated') for z in [a,b]):
            cnt['unavailable']+=1;continue
        require(dict(a['request'],lora=[{'id':0,'scale':0}])==b['request'] and a['server_lora']==[] and b['server_lora']==b['request']['lora'],i+' settings differ')
        same=a['input_ids']==b['input_ids']
        require(same==(a['prompt']==b['prompt']),i+' different tokenization')
        if role=='draft':require(same,i+' draft input drift')
        content=a['output']==b['output'];raw=a['output_ids']==b['output_ids'] and a['status']==b['status']
        group='same_input' if same else 'changed_input'
        cnt[group]+=1;cnt[group+'_different_text']+=int(not content);cnt[group+'_different_tokens_or_status']+=int(not raw)
        left=right=''
        if role in ('draft','final'):
            left,right=[V.label(x,role=='draft') for x in [a,b]]
            cnt[group+'_different_strict_label_or_availability']+=int(left!=right)
            cnt[group+'_opposite_valid_labels']+=int(left!=right and {left,right}<=DECISIONS)
        ledger.append(dict(id=i,case=s['case'],role=role,same_input=same,same_text=content,same_tokens_and_status=raw,standalone_label=left,scale_zero_label=right))
    if ledger:V.dumpcsv(out/'standalone_vs_zero.csv',ledger)
    return dict(available=True,planned=len(planned),pending=len(planned)-len(alone),by_role=counts)
def run(root,out,model=None,complete=False):
    out.mkdir(parents=True,exist_ok=True)
    if not model:
        model=root/'experiment/models/mistral-7b-instruct-v0.2.Q4_K_M.gguf'
        if not model.is_file():model=None
    recover=V.vocab_decoder(model) if model else None
    report={};new=report['supplements']={}
    for k,sub in [('reminder','results'),('order_probe','observed')]:
        plan,doc=frozen(root,k)
        folder=root/k/sub
        if not (folder/'config.json').is_file():
            require(not complete,'missing '+k)
            new[k]=dict(planned=len(plan),pending=len(plan),frozen=True);continue
        cfg=read(folder/'config.json')
        if k=='reminder':
            require(cfg['script_sha256']==V.SCRIPT and cfg['study_sha']==doc['study_sha'] and cfg['max_new_tokens']==V.CAP,'reminder settings')
            res,obs=checkrun(folder,plan,k,True,32,None,recover,complete,freeze_time=doc['created'])
            res['scores']=reminder_counts(plan,obs)
            if not res['pending'] and (folder/'scores.json').is_file():
                require(res['scores']==read(folder/'scores.json'),'reminder score mismatch');res['scores_verified']=True
        else:
            require(cfg['script_sha256']==doc['file_hashes'] and cfg['max_new_tokens']==dict(benefit=8) and cfg['grammar']==GRAMMAR and cfg['freeze_sha256']==PINS[k] and cfg['original_events_sha256']==doc['original_events_sha256'],'order settings')
            res,obs=checkrun(folder,plan,k,True,8,GRAMMAR,recover,complete,True,doc['recorded_utc'])
            res['scores']=order_counts(plan,obs)
            if not res['pending'] and (folder/'summary.json').is_file():
                require(res['scores']['both_orders']==read(folder/'summary.json')['both_orders'],'mapping score mismatch');res['paired_scores_verified']=True
        new[k]=res
    L=root/'label_probe';found={}
    if (L/'FREEZE.json').exists():
        doc=read(L/'FREEZE.json')
        require(doc['grammar']==FORCED and doc['source_event_hash']==PARENT and doc['planned']=={'B':288,'C':36},'label replay metadata')
        for path,h in doc['inputs'].items():
            q=(L/path).resolve();require(q.is_relative_to(root.resolve()),'unexpected input outside project');checkfile(q,h)
        for file in L.rglob('config.json'):
            mode=read(file).get('mode','')
            if mode in ['label_probe_B','label_probe_C']:
                require(mode[-1] not in found,'multiple replay folders')
                found[mode[-1]]=file.parent
    else:require(not complete,'missing label freeze')
    contexts={}
    for w in ['B','C']:
        name='label_probe_'+w
        plan,source=replay_plan(root,w,recover)
        if (L/f'plan_{w}.jsonl').exists():
            require(plan==loads((L/f'plan_{w}.jsonl').read_bytes()),name+' differs from source')
        elif complete:raise ValueError(name+' source replay plan missing')
        if w not in found:
            require(not complete,'missing '+name)
            new[name]=dict(planned=len(plan),pending=len(plan),source_verified=True);continue
        folder=found[w];cfg=read(folder/'config.json')
        require(cfg['script_sha256']==doc['inputs'] and cfg['max_new_tokens']==dict(relay=32) and cfg['grammar']==FORCED and cfg['freeze_sha256']==filehash(L/'FREEZE.json') and cfg['parent_events_sha256']==PARENT[w],'forced settings')
        res,obs=checkrun(folder,plan,name,w=='B',32,FORCED,recover,complete,True,doc['recorded_utc'])
        for s in plan:
            e=obs.get(s['id'])
            if e and 'request' in e:
                require(e['source_id']==s['source_id'] and e['input_ids']==source[e['source_id']]['input_ids'] and e['request']==s['request'],s['id']+' source drift')
        if (folder/'dispatch.jsonl').exists():
            byid=index(plan)
            for sent in loads((folder/'dispatch.jsonl').read_bytes()):
                s=byid[sent['id']]
                require(sent['source_id']==s['source_id'] and sent['input_ids']==source[s['source_id']]['input_ids'],s['id']+' dispatch history')
        res['scores'],contexts[w]=forced_scores(w,plan,obs,source,out)
        new[name]=res
    if len(contexts)==2:report['dependent_replay_paths']=links(contexts['B'],contexts['C'],out)
    report['standalone_vs_loaded_zero']=compare_standalone(root,out,recover,complete)
    report['totals_supplements_only']=dict(planned=sum(v['planned'] for v in new.values()),pending=sum(v['pending'] for v in new.values()),
        attempted=sum(v.get('events',{}).get('attempted',0) for v in new.values()),
        token_decodes=sum(v.get('token_decodes') or 0 for v in new.values()) if recover else None,
        engineering_probe_calls=sum(v.get('probe',{}).get('probe_calls',0) for v in new.values()))
    (out/'extra_audit.json').write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+'\n')
    return report
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',nargs='?',type=Path,default=HERE.parent)
    cli.add_argument('--out',type=Path,default=HERE/'observed')
    cli.add_argument('--model',type=Path)
    cli.add_argument('--complete',action='store_true')
    a=cli.parse_args();r=run(a.root,a.out,a.model,a.complete)
    for k,d in r['supplements'].items():print(k,d['planned']-d['pending'],'of',d['planned'])
    print(json.dumps({k:v for k,v in r.items() if k!='supplements'},indent=2))
