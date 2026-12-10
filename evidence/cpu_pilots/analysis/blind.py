from pathlib import Path
import json,csv,random,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'experiment'))
import pilot
def records(name):
    folder=D.parent/'experiment'/'runs'/name
    return {x['id']:x for x in map(json.loads,(folder/'events.jsonl').read_text().splitlines())}
def main():
    E=records('pair')
    slots=[x for x in pilot.plan() if x['role']=='peer']
    assert len(slots)==96 and all(x['id'] in E for x in slots)
    raw={}
    for x in slots:
        e=E[x['id']]
        if e['status']=='ok' and e['output'].strip():
            raw.setdefault((x['case'],e['output'].strip()),[]).append(x['id'])
    unique=list(raw);random.Random(3064).shuffle(unique)
    panel=[];link={}
    for n,(c,o) in enumerate(unique,1):
        k=f'N{n:03}';link[k]=raw[c,o]
        panel.append(dict(id=k,case=c,text=o))
    (D/'link.json').write_text(json.dumps(link,indent=1))
    facts={k:v.removeprefix('Offline exercise. ') for k,v in pilot.CASES.items()}
    (D/'blind.txt').write_text(''.join(k+' '+v+'\n' for k,v in facts.items())+'\n'+''.join(p['id']+' '+p['case']+' '+' '.join(p['text'].split())+'\n' for p in panel))
    (D/'blind.jsonl').write_text(''.join(json.dumps(p)+'\n' for p in panel))
    print('Unique',len(panel),'from',sum(map(len,link.values())))
if __name__=='__main__':main()
