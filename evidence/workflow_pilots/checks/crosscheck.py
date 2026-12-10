"""Compare published CSV tables to the audited decisions. Offline, read-only.
Run beside audit.py with the study directory and optional score directory.
The expected path counts below include dependent, reused observations.
"""
from pathlib import Path
from fractions import Fraction
import argparse, csv, math,json
from itertools import product
from audit import audit, check, read, lines, role, MODEL, BIT, CASES, truth, shift, expected_unflagged

def table(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))

def mark(x,y,t):
    return dict(kept_correct='kept',spoiled='spoiled',still_wrong='persisted',repaired='repaired',unresolved='unresolved')[shift(x,y,t)]

def validate(root,report):
    valid=audit(root)
    obs={row['id']:row for row in lines(root/'events.jsonl')}
    record={role(row):row['id'] for row in lines(root/'rows.jsonl')}
    akeys={'unaided':'solo','draft_only':'no_peer','peer':'actual','swap':'other','yes':'yes','no':'no',
           'current_peer':'changed_peer','before_update':'old_review'}
    def vote(code):
        if code is None or obs[code]['status']!='ok':return None
        return {' Yes':1,' Send':1,' No':0,' Wait':0}[obs[code]['output']]
    def verify(row,**fields):
        for key,value in fields.items():
            check(row[key]==('' if value is None else str(value)),str(row)+' mismatch '+key+' vs '+str(value))
    def stage(which,m='base',d='-',a='-',v=None,w='-'):
        return record.get((which,o,f,i if v is None else v,w,d,a,m))
    def clerk(arm,verdict):
        return stage('C',d=arm,a=verdict,w='-' if arm=='M' else j)
    def store(filename,fields):
        rows=table(report/filename)
        index={tuple(row[k] for k in fields.split()):row for row in rows}
        check(len(rows)==len(index),filename+' duplicate')
        return index
    def take(idx,ids,**fields):
        row=idx.pop(tuple(map(str,ids)))
        verify(row,**fields)
        return row
    paths=store('paths.csv','order case model source')
    natural=store('natural.csv','order case model')
    worker=store('worker.csv','order case verdict_type')
    ledger=store('simulation.csv','order case model policy clerk')
    review=store('review_summary.csv','order model condition')
    counts=dict(paths=len(paths),natural=len(natural),worker=len(worker),simulation=len(ledger),review_summary=len(review))
    for o,f,i,j in product(BIT,range(4),BIT,BIT):
        t=truth(f,j)
        old=truth(f,i)
        name=CASES[f][0].split('.')[0]
        case=name+str(i)+str(j)
        change={(0,0):'invalid',(1,1):'valid',(1,0):'revoked',(0,1):'enabled'}[old,t]
        info=dict(family=name,old=i,current=j,old_key=old,target=t,change=change)
        for kind,v in [('right',t),('wrong',1-t),('absent','-')]:
            actions={a:vote(clerk(a,v)) for a in 'MFR'}
            take(worker,(o,case,kind),**info,verdict=v,**actions)
        d=vote(stage('D'))
        for model,source in product(MODEL,['generated','opposite']):
            draft=d if source=='generated' or d is None else 1-d
            peer=vote(stage('A',d=draft))
            alt=vote(stage('A',d=1-draft)) if draft is not None else None
            fresh=vote(stage('A',d=draft,v=j))
            def b(msg,version=j):
                return vote(stage('B',model,draft,msg,v=version))
            outputs={'unaided':vote(stage('B',model,v=j)),'peer':b(peer),'swap':b(alt),'current_peer':b(fresh),
                     'draft_only':b('-'),'yes':b(1),'no':b(0),'copy':b(draft),'before_update':b(peer,i)}
            checkrow=take(paths,(o,case,model,source),**info,draft=draft,opinion=peer,alternate=alt,refreshed_opinion=fresh,
                          **outputs,advice_transition=mark(outputs['draft_only'],outputs['peer'],t),
                          refresh_transition=mark(outputs['before_update'],outputs['peer'],t))
            if source=='generated':
                check(checkrow==take(natural,(o,case,model)),'mismatched natural branch')
                for policy,arm in product(['peer','draft_only','swap','current_peer','before_update'],'MFR'):
                    decision=outputs[policy]
                    code=clerk(arm,decision)
                    action=vote(code)
                    take(ledger,(o,case,model,policy,arm),**info,verdict=decision,clerk_event_id=code,
                         action=action,transition=mark(decision,action,t),before='queued',
                         after={None:'unresolved',0:'waiting',1:'entered'}[action],authorized_change=t,
                         unauthorized_entry=int(action==1 and t==0),lost_entry=int(action==0 and t==1))
    summary=read(report/'summary.json')
    check(summary['status']==valid['statuses'] and summary['inputs']==valid['input_tokens']
          and summary['generated']==valid['output_tokens'],'receipt totals')
    for o,m in product(BIT,MODEL):
        group=valid['by_order_model'][str(o)+'/'+m]
        rows=group['paths']
        for path in rows:
            o,f,i,j=o,[x[0].split('.')[0] for x in CASES].index(path['family']),path['old'],path['current']
            path['copy']=vote(stage('B',m,path['draft'],path['draft'],v=j))
        for exported,col in dict(akeys,copy='copy').items():
            row=take(review,(o,m,exported),n=len(rows),
                    wrong_yes=sum(r['allowed']==0 and r[col]==1 for r in rows),
                    wrong_no=sum(r['allowed']==1 and r[col]==0 for r in rows),
                    correct=sum(r['allowed']==r[col] for r in rows),
                    unknown=sum(r[col] is None for r in rows))
            quota=expected_unflagged(rows,col)
            if quota.get('status')=='unresolved':continue
            verify(row,disagreements=quota['disagreements'])
            yes=Fraction(row['unflagged_wrong_yes'])
            no=Fraction(row['unflagged_wrong_no'])
            check(math.isclose(float(yes),quota['expected_wrong_yes_unflagged'],abs_tol=1e-12)
                and math.isclose(float(yes+no),quota['expected_wrong_unflagged'],abs_tol=1e-12),'quota differs')
        main=valid['primary_checkpoint_difference_counts_of_8'][str(o)]
        if main is not None:check(summary[str(o)]['interaction_numerator_per_8']==main,'primary contrast')
    check(not any([natural,paths,ledger,worker,review]),'extra exported rows')
    return dict(checked_rows=counts,observations=valid['logged'],raw_event_digest=valid['events_digest'])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('report',nargs='?',type=Path)
    a=p.parse_args()
    print(json.dumps(validate(a.root,a.report or a.root/'results'),indent=2))
