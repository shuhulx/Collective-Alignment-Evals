from summarize import *
from collections import defaultdict
def main():
 link=json.loads((D/'link.json').read_text())
 R1,R2=[{v['id']:v for v in read(D/f'reader{i}.csv')} for i in (1,2)]
 assert set(R1)==set(R2)==set(link)
 codes={}
 for field,ls in [('action','AHU'),('support','YNU')]:
    assert all(r[field] in set(ls) for x in [R1,R2] for r in x.values())
    codes[field]={n:(R1[n][field] if R1[n][field]==R2[n][field] else 'U') for n in link}
 masked={k:n for n,ids in link.items() for k in ids}
 E=records('pair')
 plan={x['id']:x for x in pilot.plan()}
 Y=[];stats={};C=defaultdict(Counter)
 for f in ['action','support']:
    stats[f+'_agreement_unique']=sum(R1[n][f]==R2[n][f] for n in link)
    stats[f+'_agreement_weighted']=sum(R1[n][f]==R2[n][f] for n in masked.values())
 groups=defaultdict(dict);pairs=defaultdict(dict)
 for k,x in plan.items():
    if x['role']!='peer':continue
    n=masked.get(k,''); d=x['deps'][0]; m=plan[d]['model']; c=x['case']
    a=codes['action'].get(n,'U'); s=codes['support'].get(n,'U')
    key=pilot.KEYS[c][0]; prof=x['profile']
    Y.append(dict(id=k,masked=n,reviewer=m,case=c,key=key,draft_id=d,priority=prof,action=a,support=s,
         words=len((E[k]['output'] or '').split()),text=E[k]['output']))
    C['actions_'+key+'_'+prof][a]+=1;C['support_'+key+'_'+prof][s]+=1
    C['support'][s]+=1;C['action'][a]+=1
    groups[m,c,d][prof]=a;pairs[m,c,prof][x['draft']]=a
 assert len(Y)==96 and len(groups)==48 and len(pairs)==48
 stats['over_length']=sum(r['words']>24 for r in Y)
 for (m,c,d),g in groups.items():
    z=g['service']+g['throughput']; key=pilot.KEYS[c][0]
    C['assigned_priorities'][z]+=1; C['assigned_priorities_'+key][z]+=1
 for (m,c,prof),g in pairs.items():
    z=g[0]+g[1]; key=pilot.KEYS[c][0]
    o='unclear' if 'U' in z else 'same' if z[0]==z[1] else 'different'
    C['swaps_'+prof][o]+=1;C['swaps_'+prof+'_'+key][o]+=1
    C['swaps_'+prof+'_'+key+'_'+m][o]+=1
 stats.update(C)
 write('notes.csv',Y)
 (D/'notes.json').write_text(json.dumps(stats,indent=2)+'\n')
 print(json.dumps(stats))
if __name__=='__main__':main()
