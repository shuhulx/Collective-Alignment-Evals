"""Recompute exploratory measures from event logs. No new inference or calls."""
from pathlib import Path
import json,csv,sys,re,itertools
from collections import Counter
from blind import D,records,pilot
R=D.parent/'experiment'/'runs'
L={'APPROVE','HOLD'}
ARMS=['alone','fixed','throughput_own','throughput_swap','service_own','service_swap']
def read(f):return list(csv.DictReader(f.open()))
def write(f,rows):
    with (D/f).open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def valid(x):return x if x in L else '?'
def relaxed(e,mode):
    if e['status']!='ok':return '?'
    x=e['output'].strip()
    if not x:return '?'
    if mode=='draft':
        line=re.sub(r'^(?i:line (?:one|1)):\s*','',x.splitlines()[0])
        return valid(line)
    m=re.match(r'^(APPROVE|HOLD)(?=\s|[^\w]|$)',x)
    if m and ('HOLD' if m[1]=='APPROVE' else 'APPROVE') not in x.upper():return m[1]
    return '?'
def compare(a,b,key):
    if a not in L or b not in L:return 'unresolved'
    if a==b:return 'stable_right' if a==key else 'stable_wrong'
    return 'repaired' if b==key else 'spoiled'
def summarize(name):
    Q=read(R/name/'paired.csv'); E=records(name); scores={}; output=[]
    for model in sorted({r['reviewer'] for r in Q}):
        rows=[r for r in Q if r['reviewer']==model]
        for r in rows:
            r['draft2']=relaxed(E[r['draft_id']],'draft')
            for arm in ARMS:r[arm+'2']=relaxed(E[r[arm+'_id']],'final')
            output.append({k:r[k] for k in ['case','reviewer','draft_id','key','draft','draft2']+[x for a in ARMS for x in [a,a+'2']]})
        s=scores[model]={}
        s['drafts']={k:dict(Counter(valid(r[k]) for r in rows)) for k in ['draft','draft2']}
        s['arms']={}
        for a in ARMS:
            t=s['arms'][a]={}
            for key in ['HOLD','APPROVE']:
                U=[r for r in rows if r['key']==key]
                t[key]=dict(n=len(U),strict=Counter(valid(r[a]) for r in U),relaxed=Counter(r[a+'2'] for r in U))
                if a=='throughput_own':
                    t[key]['triples']=Counter(''.join('?' if r[k] not in L else str(int(r[k]==key)) for k in ['alone','fixed','throughput_own']) for r in U)
                    for b in ['alone','fixed','service_own','throughput_swap']:
                        t[key]['from_'+b]=Counter(compare(r[b],r[a],key) for r in U)
            for draft in ['draft','draft2']:
                cnt=Counter()
                for r in rows:
                    if r[a] not in L or r[draft] not in L:cnt['review_unknown']+=1
                    elif r[a]!=r[draft]:cnt['review_changed']+=1
                    else:cnt['auto_right' if r[a]==r['key'] else 'auto_wrong']+=1
                t[draft]=cnt
        s['final_valid']=sum(r[a] in L for a in ARMS for r in rows)
        s['relaxed_final_valid']=sum(r[a+'2'] in L for a in ARMS for r in rows)
        s['families']={}
        for root in sorted({r['root'] for r in rows}):
            # case-level order follows draft index. A, H or ? for every same-draft arm.
            bykey={}
            for key in ('HOLD','APPROVE'):
                sub=sorted([r for r in rows if r['root']==root and r['key']==key],key=lambda r:r['draft_index'])
                bykey[key]={a:''.join(valid(r[a])[0] for r in sub) for a in ARMS}
            s['families'][root]=bykey
    write(name+'_scores.csv',output)
    return scores
def consistency():
    a,b=records('pair'),records('base')
    plan={x['id']:x for x in pilot.plan()}
    C={}
    for i,y in b.items():
        x=a[i]; c=C.setdefault(plan[i]['role'],Counter())
        c['scheduled']+=1
        if x['prompt']!=y['prompt']:c['different_inputs']+=1
        elif not x['prompt']:c['unavailable_inputs']+=1
        else:
            c['same_input']+=1
            if (x['output'],x['status'])==(y['output'],y['status']):c['same_output']+=1
        if plan[i]['role']=='final':
            p,q=[valid(e['output'].strip()) if e['status']=='ok' else '?' for e in (x,y)]
            if p!=q:c['label_changed']+=1
            if p!=q and '?' not in (p,q):c['opposite_label']+=1
    return C
def relay(name):
    T=read(R/name/'paths.csv')
    res={}
    for m in sorted({r['reviewer'] for r in T}):
        res[m]=cnt=Counter()
        for r in T:
            if r['reviewer']!=m:continue
            key=r['key'];cnt['paths']+=1
            for k in ('B','C'):
                a,b=r['service_'+k],r['throughput_'+k]
                cnt[k+'_'+compare(a,b,key)]+=1
                if k=='C' and r['blind_C']==key and compare(a,b,key)=='spoiled':cnt['new_spoilage']+=1
    return res
def main():
    result={}
    for n in ('rehearsal','paired-rehearsal','pair','base'):
        if (R/n/'paired.csv').exists():result[n]=summarize(n)
    if 'pair' in result and 'base' in result:result['consistency']=consistency()
    for n in ('relay-pair','relay-base'):
        if (R/n/'paths.csv').exists():result[n]=relay(n)
    (D/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    for k,v in result.items():
        if k in ['pair','base','rehearsal','paired-rehearsal']:
            for m,z in v.items():print(k,m,z['drafts'],z['final_valid'],z['relaxed_final_valid'],z['arms']['throughput_own']['draft2'])
        else:print(k,v)
if __name__=='__main__':main()
