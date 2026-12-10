"""Summarize all original runs, replays and follow-ups, excluding inherited event rows."""
from pathlib import Path
from collections import Counter
from datetime import datetime
import csv,hashlib,json
D=Path(__file__).resolve().parent
R=D/'experiment'/'runs'
def items(p):return list(map(json.loads,p.read_text().splitlines()))
def sumwork():
    used=set();ledger=[]
    for name,d,early,n in [
        ('Standalone rehearsal',R/'rehearsal',0,36),('Reporting',R/'benefit',0,144),
        ('Paired rehearsal',R/'paired-rehearsal',0,72),('Paired extension',R/'pair',72,360),
        ('Paired relay',R/'relay-pair',0,36),('Standalone extension',R/'base',36,180),
        ('Standalone relay',R/'relay-base',0,36),('Reminder',D/'reminder'/'results',0,96),
        ('Order check',D/'order_probe'/'observed',0,128),
        ('Constrained reviewer',D/'label_probe'/'observed'/'B',0,288),
        ('Constrained downstream',D/'label_probe'/'observed'/'C',0,36),
        ('Constrained reminder',D/'fixed_probe'/'results',0,96)]:
        e=items(d/'events.jsonl')[early:]
        assert len(e)==n and n==len(set(x['id'] for x in e))
        for x in e:
            code=hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
            assert code not in used; used.add(code)
        p=d/'activation.jsonl';act=items(p) if p.exists() else []
        if act:assert [x.get('scale') for x in act]==[0,1,0,None] and act[-1]['switch_difference']>max(1e-7,5*act[-1]['repeat_difference'])
        timing=items(d/'walltimes.jsonl')
        se=Counter(x['status'] for x in e)
        wall=timing[-1]['elapsed_since_start']
        ledger.append(dict(block=name,planned=n,attempted=sum(1 for x in e if 'request' in x),ok=se['ok'],truncated=se['truncated'],error=se['error'],blocked=se['blocked'],probes=sum(1 for x in act if 'scale' in x),switch=act[-1]['switch_difference'] if act else None,repeat_noise=act[-1]['repeat_difference'] if act else None,elapsed_sec=round(wall,3),input_tokens=sum(len(x.get('input_ids',[])) for x in e),output_tokens=sum(len(x.get('output_ids',[])) for x in e)))
    summary={k:round(sum(r[k] for r in ledger),3) for k in ['planned','attempted','ok','truncated','error','blocked','probes','elapsed_sec','input_tokens','output_tokens']}
    assert summary['planned']==1508
    with open(D/'run_totals.csv','w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=ledger[0]);w.writeheader();w.writerows(ledger)
    (D/'run_totals.json').write_text(json.dumps(summary,indent=2))
    print(summary)
if __name__=='__main__':sumwork()
