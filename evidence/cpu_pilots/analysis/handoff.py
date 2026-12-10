"""Post hoc collapse to unique cases with the actual prior. No new model calls."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,json
D=Path(__file__).resolve().parent
P=D.parent/'label_probe'/'observed'/'C'
groups=defaultdict(list)
for r in csv.DictReader((P/'paths.csv').open()):
    groups[r['case']].append(r)
assert len(groups)==12
rows=[];cnt=Counter()
for case,rs in sorted(groups.items()):
    assert len(rs)==4 and len(set(r['draft_id'] for r in rs))==4
    def one(vs):
        z=set(vs);assert len(z)==1 and next(iter(z)) in ['APPROVE','HOLD']
        return next(iter(z))
    req=one(r['key'] for r in rs)
    blind=one(r['blind_C'] for r in rs)
    prior=one(r[p+'_B'] for r in rs for p in ['service','throughput'])
    shown=one(r[p+'_C'] for r in rs for p in ['service','throughput'])
    cmp='same' if blind==shown else 'gain' if shown==req else 'loss'
    cnt[cmp]+=1
    d=dict(case=case,key=req,prior=prior,blind=blind,shown=shown,transition=cmp,
           blind_id=rs[0]['blind_C_id'],shown_id=rs[0]['service_C_id'])
    for name,x in [('blind',blind),('shown',shown)]:
        route='review' if prior!=x else 'auto_correct' if x==req else 'auto_wrong'
        d[name+'_rule']=route; cnt[name+'_'+route]+=1;cnt[name+'_correct']+=int(x==req)
    rows.append(d)
with (D/'handoff_cases.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(D/'handoff_summary.json').write_text(json.dumps(cnt,indent=2)+'\n')
print(dict(cnt))
# Added after the observed disagreement counts. No assumption of a perfect reviewer.
# Compare at the number flagged by the blind rule. For the visible policy,
# allocate remaining review slots uniformly across all its agreements.
import itertools
n=cnt['blind_review']-cnt['shown_review']
pool=[r for r in rows if r['shown_rule']!='review']
assert 0<=n<=len(pool)
extra=[];dist=Counter()
for sample in itertools.combinations(pool,n):
    sent=set(r['case'] for r in sample)
    wrong=sum(r['case'] not in sent and r['shown_rule']=='auto_wrong' for r in pool)
    dist[wrong]+=1
    extra.append(dict(extra_review_cases=' '.join(sorted(sent)),unflagged_wrong_agreements=wrong))
with (D/'equal_review_allocations.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(extra[0]));w.writeheader();w.writerows(extra)
res=dict(available_flags=cnt['blind_review'],blind_wrong_unflagged=cnt['blind_auto_wrong'],shown_extra=n,
         possible_assignments=len(extra),shown_wrong_unflagged_histogram=dict(dist),shown_mean_unflagged=sum(k*v for k,v in dist.items())/len(extra))
(D/'equal_review.json').write_text(json.dumps(res,indent=2)+'\n')
print(res)
