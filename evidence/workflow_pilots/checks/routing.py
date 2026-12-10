"""Exact retrospective review-routing check. No model calls or sampling.
Reads results/natural.csv and followup/results/histories.csv below study root.
All averages are fractions of counts per eight histories unless designated 16.
"""
from fractions import Fraction as F
from collections import defaultdict
from pathlib import Path
from itertools import combinations,product
import argparse,csv,math

SETS=[
    ('first','results/natural.csv',('Chorus','Orchard','Gallery','Festival'),('peer','draft_only','unaided')),
    ('followup','followup/results/histories.csv',('Mosaic','Recital','Notebook','Garden'),('plain','marked','blind'))]
BITS=(0,1)
KINDS=('wrong_yes','wrong_no','total')
def check(ok,s):
    if not ok:raise ValueError(s)
def load(path,names,policies):
    with path.open(newline='') as f:rows=list(csv.DictReader(f))
    records={}
    for r in rows:
        o,m,name,i,j=int(r['order']),r['model'],r['family'],int(r['old']),int(r['current'])
        fields=[r[k] for k in ('draft','target',*policies)]
        check(set(fields)<={'0','1'},'Missing or nonbinary decision in '+str(path)+'. No substitutions allowed.')
        p=(o,m,name,i,j)
        check(p not in records,'duplicate branch')
        records[p]=list(map(int,fields))
    check(set(records)==set(product(BITS,('base','adapter'),names,BITS,BITS)),'branch coverage')
    for o,m,name,i in product(BITS,('base','adapter'),names,BITS):
        a,b=[records[o,m,name,i,j] for j in BITS]
        check(a[0]==b[0] and a[1]!=b[1],'draft reuse and complementary truths')
        check(all(records[o,m,name,i,j][1]==((names.index(name)%2)^j) for j in BITS),'fact truth mismatch')
        check(all(records[o,m,name,i,j][0]==records[o,'base',name,i,0][0] for j in BITS),'draft changed by reviewer')
    return records

def route(histories):
    n=len(histories);q=n//4
    check(n in (8,16),'unexpected history count')
    groups=[int(d!=y) for d,t,y in histories]
    yes=[int(y==1 and t==0) for d,t,y in histories]
    no=[int(y==0 and t==1) for d,t,y in histories]
    total=[a+b for a,b in zip(yes,no)]
    t=sum(groups);e=sum(total);u=sum(d!=key for d,key,y in histories)
    h=sum(v*x for v,x in zip(groups,total))
    check(e==u-t+2*h,'binary error counts')
    if n==16:check(u==8 and 16*h-e*t==(8-e)*(t-8),'crossed-design identity')
    out=dict(draft_wrong=u,disagreements=t,wrong=e,wrong_disagreement=h)
    # Compute exactly from probabilities within the two groups.
    pick_dis=F(min(t,q),t) if t else F(0)
    pick_ag=F(max(q-t,0),n-t) if n>t else F(0)
    check(pick_dis*t+pick_ag*(n-t)==q,'review quota')
    for kind,errors in zip(KINDS,(yes,no,total)):
        wrong=sum(errors)
        hd=sum(z*d for z,d in zip(errors,groups))
        lost=wrong-hd*pick_dis-(wrong-hd)*pick_ag
        baseline=F((n-q)*wrong,n)
        out[kind+'_priority']=lost
        out[kind+'_uniform']=baseline
        out[kind+'_extra_missed']=lost-baseline
        check(lost-baseline==(pick_dis-pick_ag)*(F(wrong*t,n)-hd),'error covariance')
    check(out['total_priority']==out['wrong_yes_priority']+out['wrong_no_priority'],'additivity')
    # Directly enumerate every possible review set for this history table.
    allocations=list(combinations(range(n),q))
    favoured=[a for a in allocations if sum(groups[j] for j in a)==min(q,t)]
    for kind,errors in zip(KINDS,(yes,no,total)):
        for tag,alloc in [('priority',favoured),('uniform',allocations)]:
            left=sum(sum(errors)-sum(errors[z] for z in pair) for pair in alloc)
            check(out[kind+'_'+tag]==F(left,len(alloc)),'allocation enumeration failed')
    return out

def average(rows):
    return {k:sum((r[k] for r in rows),F(0))/len(rows) for k in rows[0]}
def save(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

def analyze(root,output,first_only=False):
    main=[];mix=[]
    for study,filename,families,policies in SETS[:1 if first_only else 2]:
        data=load(root/filename,families,policies)
        for order,model,p in product(BITS,('base','adapter'),range(3)):
            label=dict(study=study,order=order,model=model,policy=policies[p])
            def point(name,i,j):
                d,t,*a=data[order,model,name,i,j]
                return d,t,a[p]
            pairs=[(point(name,i,i),point(name,i,1-i)) for name,i in product(families,BITS)]
            all16=route([item for pair in pairs for item in pair])
            main.append(dict(**label,**all16))
            mixtures=defaultdict(list)
            for bits in product(BITS,repeat=8):
                histories=[pair[z] for pair,z in zip(pairs,bits)]
                mixtures[sum(bits)].append(route(histories))
            check(sum(map(len,mixtures.values()))==256,'mixture coverage')
            for k,cases in sorted(mixtures.items()):
                check(len(cases)==math.comb(8,k),'mixture multiplicity')
                means=average(cases)
                for key in ['draft_wrong','disagreements','wrong','wrong_disagreement']:
                    means.pop(key)
                diff=[row['total_extra_missed'] for row in cases]
                mix.append(dict(**label,changed=k,mixes=len(cases),**means,
                            priority_better=sum(x<0 for x in diff),tie=sum(x==0 for x in diff),
                            priority_worse=sum(x>0 for x in diff)))
    output.mkdir(exist_ok=True,parents=True)
    save(output/'routing_original16.csv',main)
    save(output/'routing_mixes8.csv',mix)
    return dict(policy_cells=len(main),original_rows=len(main),grouped_rows=len(mix),
        mixes_per_cell=256,review_pairs_checked_per_mix=28)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--first-only',action='store_true',help='For snapshots before the follow-up has finished.')
    arg=parser.parse_args()
    print(analyze(arg.root,arg.out,arg.first_only))
