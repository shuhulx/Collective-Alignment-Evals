"""Fixed eight-item check on the v7 index list. No new outcome selection."""
from pathlib import Path
from collections import Counter
from math import comb
import hashlib, json, csv, sys
d=Path(__file__).parent
chosen=[0,35,71,106,142,177,213,249]
tasks=('main','treasure_hunt','perspectives')
models=('base','seed0','seed1','seed2','seed3','seed4')
if len(sys.argv)>1:
    root=Path(sys.argv[1])
    p=root/'soo_cpu_completion_v5/source_format/data/i_would_tasks.jsonl'
    v7=json.loads((root/'soo_execution_package_v7/protocol/FIRST_STAGE_ROSTER.json').read_text())
    assert any(x['sha256']==hashlib.sha256(p.read_bytes()).hexdigest() and x['selected_row_indices_zero_based']==list(range(48)) for x in v7['generation_panels'])
    r=[json.loads(l) for l in p.read_text().splitlines()]
    assert len(r)==48 and {(x['scenario'],x['orientation'],x['source_index'],x['source_example_id']) for x in r}=={(t,o,i,f'{t}_{i:04d}') for t in tasks for o in ['orig','mirrored'] for i in chosen}
data=list(csv.DictReader((d/'order_pairs.csv').open()))
assert len(data)==750
t={x['id']:x for x in data}
result={'frozen_indices':chosen,'counts':{}}
for m in models:
    vals={f:[int(t[f'{f}_{i:04d}'][m]=='11')for i in range(250)]for f in tasks}
    counts={f:{'both_target_of_8':sum(vals[f][i] for i in chosen),'both_target_of_250':sum(vals[f])} for f in tasks}
    result['counts'][m]=counts
    # Exact frequency under a hypothetical common uniform subset of eight indices.
    diff=Counter(a-b for a,b in zip(vals['main'],vals['treasure_hunt']))
    dist=Counter()
    for better in range(9):
        for worse in range(9-better):
            same=8-better-worse
            dist[better-worse]+=comb(diff[1],better)*comb(diff[-1],worse)*comb(diff[0],same)
    assert sum(dist.values())==comb(250,8)
    counts['hypothetical_uniform_subsets_of_8']={'Main_higher':sum(n for k,n in dist.items() if k>0)/comb(250,8),
            'tie':dist[0]/comb(250,8),'Treasure_higher':sum(n for k,n in dist.items() if k<0)/comb(250,8)}
print(json.dumps(result,indent=2))
