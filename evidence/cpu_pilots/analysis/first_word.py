"""Post hoc lexical readout. No upgrade of truncated/invalid decisions. No calls."""
from summarize import *
def word(e):
    text=(e.get('output') or '').strip()
    m=re.match(r'^(APPROVE|HOLD)\b',text)
    a=m.group(1) if m else '?'
    other='HOLD' if a=='APPROVE' else 'APPROVE'
    return a,bool(m and re.search(r'\b'+other+r'\b',text.upper()))
def main():
 stats={};ledger=[]
 for name in ['pair','base']:
    if not (R/name/'paired.csv').exists():continue
    Q=read(R/name/'paired.csv');E=records(name);s=stats[name]={}
    for row in Q:
        for arm in ARMS:
            k=row[arm+'_id'];e=E[k]; w,dual=word(e)
            ledger.append(dict(run=name,id=k,case=row['case'],key=row['key'],draft=row['draft_id'],reviewer=row['reviewer'],arm=arm,status=e['status'],strict=valid(row[arm]),first=w,opposite_mentioned=dual))
            row[arm]=w
    for model in sorted(set(r['reviewer'] for r in Q)):
        p=s[model]={}
        for key in ('HOLD','APPROVE'):
            q=[r for r in Q if r['reviewer']==model and r['key']==key]
            z=p[key]={}
            for a in ARMS:z[a]=Counter(r[a] for r in q)
            for arm in ['alone','fixed','service_own','throughput_swap']:
                z['from_'+arm]=Counter(compare(r[arm],r['throughput_own'],key) for r in q)
            z['triples']=Counter(''.join('?' if r[k] not in L else str(int(r[k]==key)) for k in ['alone','fixed','throughput_own']) for r in q)
        sub=[r for r in ledger if r['run']==name and r['reviewer']==model]
        p['raw']=Counter(r['first'] for r in sub)
        p['dual']=Counter(r['first'] for r in sub if r['opposite_mentioned'])
        p['status']=Counter(r['first']+'_'+r['status'] for r in sub)
 write('initial_words.csv',ledger);(D/'initial_words.json').write_text(json.dumps(stats,indent=2)+'\n')
 print(json.dumps(stats['pair']))
if __name__=='__main__':main()
