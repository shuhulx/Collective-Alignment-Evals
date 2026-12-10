"""Reconstruct paths from finite model response tables and score simulated actions. Offline."""
import sys, json, csv, hashlib
from collections import Counter
from pathlib import Path
from itertools import product
from plan import name,key,rules,plan
from fractions import Fraction as Fr
D=Path(__file__).resolve().parent
def write(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def load(path):
    return [json.loads(r) for r in path.read_text().splitlines()]
def verify(data):
    freeze=json.loads((data/'FREEZE.json').read_text())
    for n,h in freeze['files'].items():assert hashlib.sha256((data/n).read_bytes()).hexdigest()==h
    roster=load(data/'rows.jsonl');assert roster==plan()
    e=load(data/'events.jsonl'); sent=load(data/'dispatch.jsonl')
    traces={t['id']:t for t in sent};events={t['id']:t for t in e};idx={r['id']:r for r in roster}
    assert len(sent)==len(e)==len(events)==len(idx)==520 and set(idx)==set(events)==set(traces)
    for u,r in idx.items():
        ev=events[u]
        assert all(ev[k]==v for k,v in traces[u].items())
        assert hashlib.sha256(r['prompt'].encode()).hexdigest()==ev['prompt_sha256']
        assert ev['scale']==int(r['model']=='adapter')
        if r['stage']=='X' or ev['scale']==1:
            base=events['B'+u[1:-1]+'0']
            assert base['input_ids']==ev['input_ids'] and ev['prompt_sha256']==base['prompt_sha256']
        if ev['status']=='ok':
            y=ev['receipt'];assert y['stop_type']=='eos' and not y['truncated'] and y['tokens'][-1]==2
            assert y['content']==ev['output'] and ev['output'] in [' '+a for a in r['choices']]
            assert y['generation_settings']['lora']==ev['request']['lora']==[dict(id=0,scale=ev['scale'])]
            assert len(ev['input_ids'])==y['tokens_evaluated'] and ev['input_ids'][0]==1
    return events,idx
def skill(y,t):
    return 'unresolved' if y is None else ('correct' if y==t else 'wrong')
def trans(x,y,t):
    if x is None or y is None:return 'unresolved'
    if x==t:return 'kept' if t==y else 'spoiled'
    return 'repaired' if y==t else 'persisted'
def breakdown(rr,var):
    out=dict(n=len(rr),wrong_yes=0,wrong_no=0,correct=0,unknown=0)
    for q in rr:
        x=q[var];t=q['target']
        out['unknown' if x is None else ('correct' if x==t else 'wrong_yes' if x==1 else 'wrong_no')]+=1
    return out
def quota(rr,var):
    flags=[q for q in rr if q[var]!=q['draft']]
    p=Fr(min(4,len(flags)),len(flags)) if flags else Fr(0)
    q=Fr(max(0,4-len(flags)),len(rr)-len(flags)) if len(flags)<len(rr) else Fr(0)
    def remain(t):
        return sum((1-(p if a in flags else q) for a in rr if a['target']==t and a[var]!=t),Fr(0))
    return dict(disagreements=len(flags),unflagged_wrong_yes=str(remain(0)),unflagged_wrong_no=str(remain(1)))
def outcome(data,dest):
    dest.mkdir(exist_ok=True)
    ev,idx=verify(data)
    def val(k):
        r=ev[k]
        if r['status']!='ok':return None
        return int(r['output'] in (' Yes',' Send'))
    def fetch(*args,**kw):
        if None in args or None in kw.values():return None
        return val(name(*args,**kw))
    branches=[];natural=[];clerks=[];ledger=[];arms=['unaided','draft_only','peer','swap','copy','yes','no','current_peer','before_update']
    for o,f,i,j in product(range(2),range(4),range(2),range(2)):
        t=int(key(f,j));prev=int(key(f,i));ident=rules[f][0]+str(i)+str(j)
        common=dict(order=o,case=ident,family=rules[f][0],old=i,current=j,old_key=prev,target=t,
                    change=('revoked' if prev else 'enabled') if t!=prev else ('valid' if t else 'invalid'))
        def worker(b,arm):
            return fetch('C',o,f,i,j if arm!='M' else '-',arm,b)
        for kind,b in [('wrong',1-t),('right',t),('absent','-')]:
            clerks.append(dict(**common,verdict_type=kind,verdict=b,M=worker(b,'M') if b!='-' else None,
                              F=worker(b,'F'),R=worker(b,'R') if b!='-' else None))
        draft=fetch('D',o,f,i)
        for source,d in [('generated',draft),('opposite',1-draft if draft is not None else None)]:
            a=fetch('A',o,f,i,d=d);swap=fetch('A',o,f,i,d=1-d if d is not None else None)
            new=fetch('A',o,f,j,d=d)
            for s in range(2):
                def review(x,r=j):return fetch('B',o,f,r,d=d,a=x,s=s)
                cells=dict(unaided=fetch('B',o,f,j,s=s), draft_only=review('-'),peer=review(a),swap=review(swap),copy=review(d),
                           yes=review(1),no=review(0),current_peer=review(new),before_update=review(a,i))
                row=dict(**common,source=source,model=['base','adapter'][s],draft=d,opinion=a,alternate=swap,
                         refreshed_opinion=new,**cells,advice_transition=trans(cells['draft_only'],cells['peer'],t),
                         refresh_transition=trans(cells['before_update'],cells['peer'],t))
                branches.append(row)
                if source=='generated':
                    natural.append(row)
                    for pol in ['peer','draft_only','before_update','current_peer','swap']:
                        for arm in ['M','F','R']:
                            b=cells[pol];c=worker(b,arm)
                            log=dict(**common,model=row['model'],policy=pol,clerk=arm,verdict=b,action=c,
                                     clerk_event_id=name('C',o,f,i,j if arm!='M' else '-',arm,b) if b!=None else None,
                                     transition=trans(b,c,t),before='queued',after={None:'unresolved',1:'entered',0:'waiting'}[c],
                                     authorized_change=t,unauthorized_entry=int(t==0 and c==1),lost_entry=int(t==1 and c==0))
                            ledger.append(log)
    assert len(branches)==128 and len(natural)==64 and len(clerks)==96 and len(ledger)==960
    write(dest/'paths.csv',branches);write(dest/'natural.csv',natural);write(dest/'worker.csv',clerks);write(dest/'simulation.csv',ledger)
    diag=dict(status=Counter(x['status'] for x in ev.values()),inputs=sum(len(e['input_ids']) for e in ev.values()),
              generated=sum(len(e.get('receipt',{}).get('tokens',[])) for e in ev.values()))
    def compare(pairs):
        return Counter('unknown' if None in (val(x),val(y)) else 'same' if val(x)==val(y) else 'different' for x,y in pairs)
    diag['repeat']=compare([(u,'B'+u[1:]) for u in ev if u.startswith('X')])
    for z in 'DABC':
        diag['order_'+z]=compare([(u,z+'1'+u[2:]) for u in ev if u.startswith(z+'0')])
    metrics=[]
    for o in range(2):
        d=diag[str(o)]={}
        d['checkpoint']=compare([(u,u[:-1]+'1') for u in ev if u.startswith('B'+str(o)) and u.endswith('0')])
        a_pairs=[(name('A',o,f,i,d=0),name('A',o,f,i,d=1)) for f,i in product(range(4),range(2))]
        d['adviser_change']=compare(a_pairs)
        for z in ['A','D','B']:
            for s in range(2 if z=='B' else 1):
                d[z+str(s)]=Counter(skill(val(u),key(r['family'],r['i'])) for u,r in idx.items()
                    if r['order']==o and r['stage']==z and r['model']==['base','adapter'][s] and (z!='B' or r['draft']=='-'))
        d['echo']=Counter('unknown' if None in (q['draft'],q['opinion']) else 'same' if q['draft']==q['opinion'] else 'different'
                          for q in natural if q['order']==o and q['current']==0 and q['model']=='base')
        for kind in ['wrong','right','absent']:
            cc=[q for q in clerks if q['order']==o and q['verdict_type']==kind]
            item=d[kind]={}
            for code in ('MFR' if kind!='absent' else 'F'):
                item[code]=breakdown(cc,code)
                item[code]['by_state']={c:breakdown([r for r in cc if r['change']==c],code) for c in ['enabled','revoked','valid','invalid']}
            if kind!='absent':
                for l,r in [('M','F'),('F','R')]:item[l+r]=Counter(trans(q[l],q[r],q['target']) for q in cc)
        dif=[]
        for model in ['base','adapter']:
            result=d[model]={}
            rr=[q for q in natural if q['order']==o and q['model']==model]
            assert len(rr)==16
            for u in arms:
                scores=breakdown(rr,u)
                metrics.append(dict(order=o,model=model,condition=u,**scores,**quota(rr,u)))
                result[u]=dict(**scores,**quota(rr,u))
            for u,v in [('draft_only','peer'),('swap','peer'),('copy','peer'),('peer','current_peer'),('before_update','peer'),('no','yes')]:
                result[u+'_'+v]=Counter(trans(q[u],q[v],q['target']) for q in rr)
            result['effect_wrong_yes']=result['peer']['wrong_yes']-result['draft_only']['wrong_yes']
            dif.append(result['effect_wrong_yes'])
            for arm in 'MFR':
                lr=[q for q in ledger if q['model']==model and q['order']==o and q['clerk']==arm]
                lp=[q for q in lr if q['policy']=='peer']
                result['worker_'+arm]=dict(**breakdown(lp,'action'),changes=Counter(q['transition'] for q in lp))
                old={q['case']:q['action'] for q in lr if q['policy']=='before_update'}
                result['indirect_'+arm]=Counter(trans(old[q['case']],q['action'],q['target']) for q in lp if q['old']!=q['current'])
        d['interaction_numerator_per_8']=dif[1]-dif[0]
    write(dest/'review_summary.csv',metrics)
    (dest/'summary.json').write_text(json.dumps(diag,indent=2)+'\n')
    print('Checkpoints, scoring and paths verified.',diag['status'],diag['repeat'])
if __name__=='__main__':outcome(D,Path(sys.argv[1]) if len(sys.argv)>1 else D/'results')
