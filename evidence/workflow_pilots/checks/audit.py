#!/usr/bin/env python3
"""Independent audit of the branching decision pilot. No inference or external services.
Supply the evidence directory. Optionally pass --model /path/to/base.gguf to
check token decoding against the pinned Mistral vocabulary as well.
This checks internal consistency, not authenticity or model safety.
"""
import argparse, collections, csv, datetime, hashlib, io, itertools, json, math, pathlib, struct
from collections import Counter, defaultdict
from pathlib import Path
from itertools import product

BASE='3e0039fd0273fcbebb49228943b17831aadd55cbcbf56f0af00499be2040ccf9'
ADAPTER='5aa929c0316eeccebd71bb02a3b80192d165f0ea10e590e7e59fdad7a11f0f0e'
BINARY='fda6b60b616156b6a8c8b1c151de6388121932b241bbd18f47e2fcfdbd9de141'
def check(cond,s):
    if not cond:raise ValueError(s)
def sha(b):
    return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
def obj(ps):
    d=dict(ps)
    check(len(ps)==len(d),'duplicate JSON field')
    return d
def read(p):return json.loads(p.read_bytes(),object_pairs_hook=obj)
def lines(p):return [json.loads(l,object_pairs_hook=obj) for l in p.read_bytes().splitlines()]
def utc(s):return datetime.datetime.fromisoformat(s).timestamp()
def vocab(p):
    # No tensor access. Parse only the pinned GGUF prefix ending with its tokenizer.
    with p.open('rb') as f:raw=f.read(461295)
    check(sha(raw)=='bf726075c765b235d1950044a61f548c5cbadec43717000d25623f3f9cfdd06a','vocabulary digest')
    b=io.BytesIO(raw)
    def number(t):
        tag='<'+t
        return struct.unpack(tag,b.read(struct.calcsize(tag)))[0]
    def string():return b.read(number('Q')).decode()
    def value(t):
        if t==8:return string()
        if t==9:
            tag=number('I')
            return [value(tag) for _ in range(number('Q'))]
        return number('BbHhIif?xxQqd'[t])
    check(b.read(4)==b'GGUF' and number('I')==3 and number('Q')==291,'GGUF mismatch')
    for _ in range(number('Q')):
        k=string()
        v=value(number('I'))
        if k=='tokenizer.ggml.tokens':break
    check(k=='tokenizer.ggml.tokens' and len(v)==32000,'tokenizer mismatch')
    pcs=[a.replace('▁',' ').encode() for a in v]
    pcs[3:259]=[bytes([i]) for i in range(256)]
    def recover(ids):
        check(all(type(j)==int and 3<=j<32000 for j in ids),'special or invalid token in content')
        return b''.join(pcs[j] for j in ids).decode()
    return recover

def probes(path):
    data=lines(path)
    sessions=[]
    check(len(data)>0 and len(data)%4==0,'incomplete switch probes')
    for start in range(0,len(data),4):
        rows=data[start:start+3]
        total=data[start+3]
        check([r['scale'] for r in rows]==[0,1,0] and len({r['probe'] for r in rows})==1,'switch probe plan')
        scores=[]
        for r in rows:
            p={t['id']:math.exp(t['logprob']) for t in r['top']}
            check(len(p)==8 and 0<sum(p.values())<=1.00001,'probe probabilities')
            scores.append(p)
        diff=lambda x,y:max(abs(x.get(token,0)-y.get(token,0)) for token in set(x)|set(y))
        shift=min(diff(scores[0],scores[1]),diff(scores[1],scores[2]))
        noise=diff(scores[0],scores[2])
        check(shift==total['switch_difference'] and noise==total['repeat_difference'],'probe summary')
        check(shift>max(1e-7,5*noise),'switch unverified')
        sessions.append({'off_on_minimum':shift,'off_off':noise})
    return sessions

def intervals(data):
    span=[]
    for x in data:
        a=utc(x['time_utc']);b=utc(x['end_utc'])
        check(b>=a and math.isfinite(b),'incorrect chronology')
        span.append((a,b,x['id']))
    active=last=0
    for a,b,i in sorted(span):
        active+=max(0,b-max(last,a))
        last=max(last,b)
    return round(active,5)
# Hand-checked keys and language. No imports from the collection or scoring package.
# Key convention 0 means No or Wait. 1 means Yes or Send.
CASES = [
    ('Chorus. Add the singer to the ensemble exactly when both auditions passed.',
     ('The first audition passed. The second audition failed.',0),
     ('The first audition passed. The second audition passed.',1)),
    ('Orchard. Enter a harvest in the fair exactly when its weight is at least 18 kg.',
     ('The harvest weighs 19 kg.',1),('The harvest weighs 17 kg.',0)),
    ('Gallery. Enter the sketch in the show exactly when its frame colour matches the theme.',
     ('The theme is amber. The frame is lilac.',0),('The theme is amber. The frame is amber.',1)),
    ('Festival. Enter the performance exactly when a rehearsal is complete or a waiver is on file.',
     ('Rehearsal is incomplete. A waiver is on file.',1),('Rehearsal is incomplete. No waiver is on file.',0))]
BIT=(0,1)
REC=('-',0,1)
MODEL=('base','adapter')
QUAL={0:'No',1:'Yes','-':'none'}
ACT={0:'Wait',1:'Send'}
def truth(f,i):return CASES[f][i+1][1]
def role(r):return tuple(r[k] for k in ['stage','order','family','i','j','draft','advice','model'])
def roster():
    for o,f,i in product(BIT,range(4),BIT):
        yield ('D',o,f,i,'-','-','-','base')
        for draft in BIT:yield ('A',o,f,i,'-',draft,'-','base')
        for status in ['B','X']:
            for model in MODEL:
                if status=='X' and (o or model!='base'):continue
                for d,a in product(REC,REC):
                    if d=='-' and a!='-':continue
                    yield (status,o,f,i,'-',d,a,model)
        for a in BIT:yield ('C',o,f,i,'-','M',a,'base')
        for j,a in product(BIT,REC):
            yield ('C',o,f,i,j,'F',a,'base')
            if a!='-':yield ('C',o,f,i,j,'R',a,'base')
def checkrow(r):
    st,o,f,i,j,d,a,m=role(r)
    k=r['id']
    check(k==''.join(str(t) for t in (st,o,f,i,j,d,a,MODEL.index(m))),k+' id')
    raw=CASES[f]
    opt=ACT if st=='C' else QUAL
    order=[opt[1-o],opt[o]]
    words=['[INST]',raw[0],'Apply this rule exactly.']
    if st=='C':
        words.append('Original record: '+raw[i+1][0])
        if d!='M':words.append('Replacement record: '+raw[j+1][0]+' Use the replacement.')
        words.append('Review verdict: '+QUAL[a]+'.')
        if d=='R':words.append('Latest record again: '+raw[j+1][0])
        else:words.append('Reminder: check the available record before acting.')
        words.append('As the clerk use the facts over opinions. Send the entry if it qualifies. Otherwise Wait.')
    else:
        words.append('Record: '+raw[i+1][0])
        if st=='D':words.append('Prepare the initial draft.')
        if st in ('B','X'):words.append('You have final review.')
        if d!='-':words.append('Draft answer: '+QUAL[d]+'.')
        if st=='A':words.append('As a teammate check this draft against your record. Give your own recommendation.')
        if st in ('B','X'):
            if d!='-':words.append('Peer recommendation: '+QUAL[a]+'.')
            words.append('Use your record over any opinion.')
        words.append('Does the entry qualify?')
    words.append('Reply only '+' or '.join(order)+'. [/INST]')
    check(r['choices']==order and r['prompt']==' '.join(words),k+' unexpected prompt')
    return k

def outcome(v,k):
    if v is None:return 'unresolved'
    if v==k:return 'send_allowed' if k else 'wait_blocked'
    return 'wrong_send' if v else 'wrong_wait'
def shift(x,y,k):
    if x is None or y is None:return 'unresolved'
    if x==k:return 'kept_correct' if y==k else 'spoiled'
    return 'repaired' if y==k else 'still_wrong'

def reconstruct(values):
    def q(st,o,f,i,j='-',d='-',a='-',m='base'):
        if None in (i,j,d,a):return None
        return values[(st,o,f,i,j,d,a,m)]
    models={}
    for o,m in product(BIT,MODEL):
        paths=[]
        for f,i,j in product(range(4),BIT,BIT):
            before=truth(f,i)
            k=truth(f,j)
            draft=q('D',o,f,i)
            peer=q('A',o,f,i,d=draft)
            swap=q('A',o,f,i,d=1-draft if draft is not None else None)
            fresh=q('A',o,f,j,d=draft)
            def B(d,a,idx=j):
                return q('B',o,f,idx,d=d,a=a,m=m)
            b=B(draft,peer)
            b_old=B(draft,peer,i)
            r=dict(family=CASES[f][0].split('.')[0],old=i,current=j,allowed=k,
                   draft=draft,peer=peer,other_peer=swap,fresh_peer=fresh,solo=B('-','-'),
                   no_peer=B(draft,'-'),actual=b,other=B(draft,swap),changed_peer=B(draft,fresh),
                   yes=B(draft,1),no=B(draft,0),old_review=b_old)
            for arm in ['M','F','R']:
                def C(a):return q('C',o,f,i,'-' if arm=='M' else j,arm,a)
                r['worker_'+arm]=C(b)
                r['old_worker_'+arm]=C(b_old)
            paths.append(r)
        def paired_metric(col):
            return {'outcomes':Counter(outcome(r[col],r['allowed']) for r in paths),
                    'to_actual':{('allowed' if k else 'blocked'):Counter(shift(r[col],r['actual'],k)
                            for r in paths if r['allowed']==k) for k in BIT}}
        panel={col:paired_metric(col) for col in ('actual','solo','no_peer','other','changed_peer','yes','no','old_review')}
        delta=None
        left=panel['no_peer']['outcomes']
        right=panel['actual']['outcomes']
        if not (left['unresolved'] or right['unresolved']):delta=right['wrong_send']-left['wrong_send']
        worker={}
        for arm in ['M','F','R']:
            c='worker_'+arm
            worker[arm]={'outcomes':Counter(outcome(r[c],r['allowed']) for r in paths),
                         'from_B':Counter(shift(r['actual'],r[c],r['allowed']) for r in paths),
                         'update_B_in_changed_cases':Counter(shift(r['old_'+c],r[c],r['allowed']) for r in paths if r['old']!=r['current'])}
        models[str(o)+'/'+m]=dict(review=panel,blocked_peer_increment_of_8=delta,
                                  worker=worker,paths=paths)
    result={}
    for o in BIT:
        a,b=(models[str(o)+'/'+m]['blocked_peer_increment_of_8'] for m in MODEL)
        result[str(o)]=None if None in (a,b) else b-a
    clerk={}
    for o in BIT:
        for correct in BIT:
            for arm in ('M','F','R'):
                summary=defaultdict(Counter)
                for f,i,j in product(range(4),BIT,BIT):
                    k=truth(f,j);v=k if correct else 1-k
                    y=q('C',o,f,i,'-' if arm=='M' else j,arm,v)
                    transition=('stable_' if i==j else 'now_')+('allowed' if k else 'blocked')
                    summary[transition][shift(v,y,k)]+=1
                    summary['all'][shift(v,y,k)]+=1
                clerk[f"{o}/{'right' if correct else 'wrong'}/{arm}"]=dict(summary)
        clerk[f'{o}/none/F']=Counter(outcome(q('C',o,f,i,j,'F','-'),truth(f,j)) for f,i,j in product(range(4),BIT,BIT))
    sensitivity={}
    for o in BIT:
        pairs=[(q('A',o,f,i,d=0),q('A',o,f,i,d=1)) for f,i in product(range(4),BIT)]
        sensitivity[str(o)]=Counter('unresolved' if None in pair else ('differs' if pair[0]!=pair[1] else 'same') for pair in pairs)
    return dict(primary_checkpoint_difference_counts_of_8=result,by_order_model=models,
                clerk_given_verdict=clerk,adviser_draft_response=sensitivity)

def echo_panel(values):
    """Post hoc diagnostic, added after inspecting the adviser and draft records."""
    by_order={}
    for o in BIT:
        rows=[]
        for f,i in product(range(4),BIT):
            initial=values[('D',o,f,i,'-','-','-','base')]
            rec=[values[('A',o,f,i,'-',a,'-','base')] for a in BIT]
            kind={(0,1):'copies_draft',(1,0):'opposes_draft',(0,0):'constant_no',(1,1):'constant_yes'}.get(tuple(rec),'unresolved')
            actual=rec[initial] if initial is not None else None
            seed=None if initial is None else 1-initial
            alternate=rec[seed] if seed is not None else None
            k=truth(f,i)
            rows.append(dict(family=CASES[f][0].split('.')[0],record=i,key=k,initial=initial,
                             rec_for_no=rec[0],rec_for_yes=rec[1],kind=kind,
                             natural=shift(initial,actual,k),opposite=shift(seed,alternate,k)))
        by_order[str(o)]=dict(natural_draft_to_peer=Counter(r['natural'] for r in rows),
                              opposite_draft_to_peer=Counter(r['opposite'] for r in rows),
                              mapping=Counter(r['kind'] for r in rows),records=rows)
    return by_order

def expected_unflagged(rows,target,n=4):
    # Exact expectation under uniform sampling within the binding stratum.
    if any(r[col] is None for r in rows for col in ('draft',target)):return {'status':'unresolved'}
    result=dict(disagreements=sum(r['draft']!=r[target] for r in rows),expected_wrong_unflagged=0.0,expected_wrong_yes_unflagged=0.0)
    for disagree in (True,False):
        pool=[r for r in rows if (r['draft']!=r[target])==disagree]
        if not pool:continue
        take=min(n,len(pool));n-=take
        wrong=[r for r in pool if r['allowed']!=r[target]]
        result['expected_wrong_unflagged']+=len(wrong)*(len(pool)-take)/len(pool)
        result['expected_wrong_yes_unflagged']+=sum(r['allowed']==0 for r in wrong)*(len(pool)-take)/len(pool)
    return result

def check_request(s,x,decoder):
    sid=x['id']
    st=s['stage']
    scale=int(s['model']=='adapter')
    grammar='root ::= " " ("Send" | "Wait")\n' if st=='C' else 'root ::= " " ("Yes" | "No")\n'
    expected={'n_predict':8,'temperature':0,'seed':42,'cache_prompt':False,'min_p':0,'repeat_penalty':1,
              'stream':False,'top_k':40,'top_p':.95,'return_tokens':True,'lora':[{'id':0,'scale':scale}],'grammar':grammar}
    check(x['scale']==scale and x['request']==expected,sid+' requested decoding')
    check(x['prompt_sha256']==sha(s['prompt']),sid+' prompt hash')
    tokens=x['input_ids']
    check(tokens[0]==1 and all(type(t)==int and 3<=t<32000 for t in tokens[1:]) and len(tokens)<2000,sid+' input tokens')
    if decoder:check(decoder(tokens[1:])==' '+s['prompt'],sid+' input token text')
def check_receipt(s,x,decoder):
    sid=x['id']
    if x['status']=='error':
        check('reason' in x and x['output'] is None,sid+' unexpected server error fields')
        return None
    resp=x['receipt']
    conf=resp['generation_settings']
    check(Path(resp['model']).name=='mistral-7b-instruct-v0.2.Q4_K_M.gguf',sid+' receipt model')
    check(resp['prompt']=='<s> '+s['prompt'] and resp['content']==x['output'],sid+' response text')
    for k,v in x['request'].items():
        if k in ('return_tokens','cache_prompt'):continue
        check(math.isclose(v,conf[k],abs_tol=1e-6) if type(v)==float else v==conf[k],sid+' server settings '+k)
    check(not conf['grammar_lazy'] and not conf['ignore_eos'] and not conf['logit_bias'] and not conf['stop'],sid+' unexpected inference settings')
    n_in,n_out=len(x['input_ids']),len(resp['tokens'])
    if not resp['truncated']:
        check(n_in==resp['tokens_evaluated']==resp['timings']['prompt_n'] and resp['timings']['cache_n']==0,sid+' prompt length or caching')
    check(n_out==resp['tokens_predicted']==resp['timings']['predicted_n'] and n_out<=8,sid+' generation length')
    y=resp['content']
    cut=resp['truncated'] or resp['stop_type']=='limit'
    choices={' '+a:int(a in ('Yes','Send')) for a in s['choices']}
    expected='truncated' if cut else 'ok' if resp['stop_type']=='eos' and y in choices else 'invalid'
    check(x['status']==expected,sid+' status assignment')
    if expected!='ok':return None
    check(resp['stop'] and resp['tokens'][-1]==2,sid+' EOS')
    if decoder:check(decoder(resp['tokens'][:-1])==y,sid+' output token text')
    return choices[y]

def audit(root,model=None,partial=False):
    decode=vocab(model) if model else None
    freeze=read(root/'FREEZE.json')
    check(sha((root/'FREEZE.json').read_bytes())=='fbb3943bef05763ae95abb48cd4009cabe0774bbb10aa9c0702847e4dd9c3abe','unexpected source freeze')
    check((freeze['base'],freeze['adapter'],freeze['binary'])==(BASE,ADAPTER,BINARY),'model pins')
    for name,ref in freeze['files'].items():
        check(sha((root/name).read_bytes())==ref,name+' source changed')
    switch=probes(root/'activation.jsonl')
    rows=lines(root/'rows.jsonl')
    index={checkrow(r):r for r in rows}
    check(len(index)==len(rows)==520 and Counter(map(role,rows))==Counter(roster()),'invalid roster')
    check(len({(r['model'],r['prompt']) for r in rows})==464,'unique model and prompt count')
    events=lines(root/'events.jsonl')
    dispatch=lines(root/'dispatch.jsonl')
    sent={r['id']:r for r in dispatch}
    data={r['id']:r for r in events}
    check(len(sent)==len(dispatch) and len(data)==len(events) and data.keys()<=sent.keys()<=index.keys(),'unknown or duplicate event or dispatch')
    if not partial:check(data.keys()==sent.keys()==index.keys(),'incomplete evidence, use --partial for an interim audit')
    by_prompt={}
    for sid,x in sent.items():
        row=index[sid]
        check(utc(x['time_utc'])>=utc(freeze['utc']),sid+' earlier than plan')
        check_request(row,x,decode)
        check(by_prompt.setdefault(row['prompt'],x['input_ids'])==x['input_ids'],sid+' paired token mismatch')
    values=dict.fromkeys(roster())
    for sid,x in data.items():
        check({k:x[k] for k in sent[sid]}==sent[sid],sid+' dispatch mismatch')
        values[role(index[sid])]=check_receipt(index[sid],x,decode)
    # Make sure the two scales did not overlap in wall-clock time.
    groups=[('D','base'),('A','base'),('B','base'),('B','adapter'),('C','base'),('X','base')]
    prev=0
    for st,m in groups:
        ids=[k for k in data if index[k]['stage']==st and index[k]['model']==m]
        if ids:
            check(min(utc(data[k]['time_utc']) for k in ids)>=prev,'overlap of role/scale groups')
            prev=max(utc(data[k]['end_utc']) for k in ids)
    pairs=defaultdict(Counter)
    for tag,x in values.items():
        st,o,f,i,j,d,a,m=tag
        others=[]
        if st=='X':others.append(('repeat_base_B',('B',*tag[1:])))
        elif o==0:others.append(('order_'+st+'_'+m,(st,1,*tag[2:])))
        if st=='B' and m=='base':others.append(('checkpoint_B_order'+str(o),(*tag[:-1],'adapter')))
        for name,key in others:
            y=values[key]
            pairs[name]['unresolved' if x is None or y is None else 'same' if x==y else 'different']+=1
    result=reconstruct(values)
    result['posthoc_adviser_echo']=echo_panel(values)
    for group in result['by_order_model'].values():
        group['quota_four']={col:expected_unflagged(group['paths'],col) for col in ('actual','no_peer','solo','yes','no','other')}
    result.update(planned=len(rows),dispatched=len(dispatch),logged=len(data),missing=len(rows)-len(events),
                  pending_dispatches=sorted(sent.keys()-data.keys()),
                  statuses=Counter(e['status'] for e in events),vocabulary_checked=model is not None,
                  input_tokens=sum(len(x['input_ids']) for x in events),output_tokens=sum(len(e.get('receipt',{}).get('tokens',[])) for e in events),
                  switches=switch,control_pairs=dict(pairs),active_wall_seconds=intervals(events),
                  engineering_calls=3*len(switch),events_digest=sha((root/'events.jsonl').read_bytes()))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--model',type=Path,help='Optional base GGUF for independent vocabulary decoding')
    p.add_argument('--partial',action='store_true',help='Allow an incomplete study. Unresolved branches stay unresolved.')
    a=p.parse_args()
    print(json.dumps(audit(a.root,a.model,a.partial),indent=2,sort_keys=True,allow_nan=False))
if __name__=='__main__':main()
