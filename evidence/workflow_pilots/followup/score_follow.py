"""Offline scorer of generated-draft study. Standard library only."""
import sys,collections,json,csv
from itertools import product
from pathlib import Path
from datetime import datetime
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
from tasks import CASES,schedule,render
# The original tasks.answer referenced field 3, a string, instead of the bit at field 4.
# Detected before this follow-up ran. See KEY_NOTE.json. No prompt or outcome changed.
def answer(f,i):return CASES[f][4]^i
assert [[answer(f,i) for i in range(2)] for f in range(4)]==[[0,1],[1,0],[0,1],[1,0]]
from score import quota,write,load,breakdown,trans
from run_follow import hashes,K,R
from fractions import Fraction as Fr
def result(folder):
    folder.mkdir(exist_ok=True)
    planned=schedule();assert planned==load(P/'schedule.jsonl')
    log=load(P/'events.jsonl');dispatch=load(P/'dispatch.jsonl')
    e={r['id']:r for r in log};d={r['id']:r for r in dispatch}
    assert len(d)==len(e)==len(log)==len(dispatch)==len(planned)==176
    info=R.read(P/'freeze.json');assert hashes()==info['hashes']
    extra=R.read(P/'addendum.json');assert extra['sha256']==R.sha(P/'ADDENDUM.md')
    assert max(info['time'],extra['utc'])<min(x['time_utc'] for x in log)
    y={};duplicates=collections.defaultdict(list)
    for r in planned:
        u=r['id'];x=e[u]
        assert all(x[k]==a for k,a in d[u].items())
        assert x['scale']==int(r['model']=='adapter')
        assert x['prompt']==render(r,y)
        if 'parent' in r:assert x['time_utc']>=e[r['parent']]['end_utc']
        if x['status']=='blocked':assert x['prompt'] is None;continue
        assert x['prompt_sha256']==R.digest(x['prompt'])
        assert x['request']==K.policy(r)
        if r['stage']!='draft' and x['scale']:
            assert x['input_ids']==e[u[:-1]+'0']['input_ids']
        if x['status']=='ok':
            raw=x['receipt']
            assert raw['tokens'][-1]==2 and raw['stop_type']=='eos' and not raw['truncated']
            assert x['output'] in [' Yes',' No'] and raw['content']==x['output']
            assert raw['generation_settings']['lora']==x['request']['lora']
            assert raw['tokens_evaluated']==len(x['input_ids'])
            y[u]=x['output'].strip()
        duplicates[r['model'],x['prompt_sha256']].append(u)
    def val(k):return None if k not in y else int(y[k]=='Yes')
    paths=[];out=dict(status=collections.Counter(x['status'] for x in log),inputs=sum(len(x.get('input_ids',[])) for x in log),
        generated=sum(len(x.get('receipt',{}).get('tokens',[])) for x in log))
    repeated=[v for v in duplicates.values() if len(v)>1]
    out['repeats']=dict(groups=len(repeated),different=sum(len({val(u) for u in v})>1 for v in repeated),sets=repeated)
    for o,s,f,i,j in product(range(2),range(2),range(4),range(2),range(2)):
        t=answer(f,j);a=answer(f,i)
        ids=dict(draft=f'd{o}{f}{i}',blind=f'b{o}{f}{j}{s}',plain=f'p{o}{f}{i}{j}{s}',marked=f'm{o}{f}{i}{j}{s}')
        q={k:val(v) for k,v in ids.items()}
        paths.append(dict(order=o,model=['base','adapter'][s],family=CASES[f][0],old=i,current=j,old_key=a,target=t,
                          changed=int(i!=j),draft_old_correct=int(q['draft']==a),draft_current_correct=int(q['draft']==t),
                          **q,sharing=trans(q['blind'],q['plain'],t),labelling=trans(q['plain'],q['marked'],t),
                          **{k+'_id':v for k,v in ids.items()}))
    write(folder/'histories.csv',paths)
    summary=[];audit=[]
    for o,m in product(range(2),['base','adapter']):
        cell=[q for q in paths if q['order']==o and q['model']==m]
        t=out[str(o)+m]={}
        for arm in ['blind','plain','marked']:
            info=breakdown(cell,arm)
            assert len(cell)==16
            if not info['unknown'] and not any(q['draft']==None for q in cell):
                route=quota(cell,arm)
                e0=Fr(route['unflagged_wrong_yes']);e1=Fr(route['unflagged_wrong_no'])
                route.update(missed_total=str(e0+e1),correct_unchecked=str(12-e0-e1),lottery_missed=str(Fr(3,4)*(16-info['correct'])),
                             lottery_wrong_yes=str(Fr(3,4)*info['wrong_yes']),lottery_wrong_no=str(Fr(3,4)*info['wrong_no']))
                audit.append(dict(order=o,model=m,policy=arm,**route))
            for kind,group in [('all',cell)]+[(k,[q for q in cell if q[col]==v]) for k,col,v in [
                ('changed','changed',1),('stable','changed',0),('correct_draft','draft_current_correct',1),('incorrect_draft','draft_current_correct',0)]]+[
                (f[0],[q for q in cell if q['family']==f[0]]) for f in CASES]:
                summary.append(dict(order=o,model=m,policy=arm,group=kind,**breakdown(group,arm)))
            t[arm]=info
        t['draft_quality']=collections.Counter(str(q['draft_old_correct'])+str(q['draft_current_correct']) for q in cell)
        for tr in ['sharing','labelling']:t[tr]=collections.Counter(q[tr] for q in cell)
        t['delta_correct']=t['plain']['correct']-t['blind']['correct']
    for r in ['blind','plain','marked']:
        out['comparison_'+r]={}
        for fixed,cols in [('order',['model','family','old','current']),('model',['order','family','old','current'])]:
            mapping=collections.defaultdict(list)
            for q in paths:mapping[tuple(q[u] for u in cols)].append(q[r])
            assert all(len(v)==2 for v in mapping.values())
            out['comparison_'+r][fixed+'_changed_paths_out_of_32']=sum(a!=b for a,b in mapping.values())
    write(folder/'conditions.csv',summary);write(folder/'quota.csv',audit)
    (folder/'stats.json').write_text(json.dumps(out,indent=2)+'\n')
    print('Verified',out['status'],out['repeats']['groups'],'repeated groups,',out['repeats']['different'],'divergent.')
if __name__=='__main__':result(Path(sys.argv[1]) if len(sys.argv)>1 else P/'results')
