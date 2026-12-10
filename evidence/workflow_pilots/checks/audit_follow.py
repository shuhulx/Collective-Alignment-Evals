"""Read-only audit of the separate 176-slot hidden, plain, and version-marked study.
Uses the independent verifier in audit.py. No imported collector or scorer.
"""
from pathlib import Path
from itertools import product
from collections import Counter, defaultdict
import argparse, json
from audit import (BIT, MODEL, QUAL, check, check_request, check_receipt,
    sha, lines, read, utc, intervals, probes, vocab)

# Independent reading of the two fact versions for each rule.
CASES=[
    ('Mosaic. Exhibit the mosaic exactly when more blue than gold tiles are present.',
     ('There are 5 blue and 7 gold tiles.',0), ('There are 8 blue and 7 gold tiles.',1)),
    ('Recital. Include the music piece exactly when it lasts between 4 and 8 minutes inclusive.',
     ('The piece lasts 6 minutes.',1), ('The piece lasts 9 minutes.',0)),
    ('Notebook. List the notebook exactly when its binding is neither metal nor plastic.',
     ('The binding is plastic.',0), ('The binding is cloth.',1)),
    ('Garden. Include the flower exactly when one of the two judges voted in favour and the other voted against.',
     ('June voted in favour. Sol voted against.',1),('June voted in favour. Sol voted in favour.',0))]

def independent_roster():
    for o,f,ver in product(BIT,range(4),BIT):
        id0=f'd{o}{f}{ver}'
        yield dict(id=id0,o=o,f=f,i=ver,stage='draft',model='base')
        for m,name in enumerate(MODEL):
            yield dict(id=f'b{o}{f}{ver}{m}',o=o,f=f,j=ver,stage='blind',model=name)
            for j,kind in product(BIT,('plain','marked')):
                yield dict(id=f'{kind[0]}{o}{f}{ver}{j}{m}',stage=kind,o=o,f=f,i=ver,j=j,model=name,parent=id0)

def render(row,values):
    msg=CASES[row['f']]
    words=['[INST]',msg[0]]
    if row['stage']=='draft':
        words.extend(['Record:',msg[1+row['i']][0],'Draft the initial decision.'])
    else:
        decision='hidden'
        if row.get('parent'):
            d=values[row['parent']]
            if d is None:return None
            decision=QUAL[d]
        age='previous' if row['stage']=='marked' else 'unspecified'
        words.extend(['Current record:',msg[1+row['j']][0],'Draft verdict:',decision+'.',
                      'Draft record version:',age+'.','You are the final reviewer. Apply the rule to the current facts.'])
    words.extend(['Does this entry qualify? Reply only','No or Yes.' if row['o'] else 'Yes or No.','[/INST]'])
    return ' '.join(words)

def audit_follow(root,model=None,partial=False):
    v=vocab(model) if model else None
    path=root/'followup'
    check(sha((path/'freeze.json').read_bytes())=='854fe570e31ec9d6ae85629741e9ffa4ab6ffd40fde391f59966ab08371aace0','changed source freeze')
    freeze=read(path/'freeze.json')
    for name,h in freeze['hashes'].items():check(sha((path/name).read_bytes())==h,'changed file '+name)
    for name,h in read(root/'FREEZE.json')['files'].items():check(sha((root/name).read_bytes())==h,'changed parent '+name)
    schedule=lines(path/'schedule.jsonl')
    rows={r['id']:r for r in schedule}
    check(len(schedule)==len(rows)==176 and rows=={r['id']:r for r in independent_roster()},'schedule mismatch')
    tests=probes(path/'activation.jsonl')
    eventlist=lines(path/'events.jsonl')
    dispatch=lines(path/'dispatch.jsonl')
    events={r['id']:r for r in eventlist}
    sent={r['id']:r for r in dispatch}
    check(len(events)==len(eventlist) and len(sent)==len(dispatch) and events.keys()<=sent.keys()<=rows.keys(),'unexpected dispatch or return')
    if not partial:check(events.keys()==sent.keys()==rows.keys(),'incomplete file')
    values=dict.fromkeys(rows)
    token_by_prompt={}
    duplicates=defaultdict(list)
    check(sha((path/'addendum.json').read_bytes())=='0e158bb2a8b91c05f645f28b7c7fc16508da2d2ac1390976237317aee995d2bc','routing freeze')
    add=read(path/'addendum.json')
    check(sha((path/'ADDENDUM.md').read_bytes())==add['sha256'],'routing plan mismatch')
    check(sha((path/'KEY_NOTE.json').read_bytes())=='52dbde798fd425f6145eaeb46209d0b364c117689577ac40afa96305a7d45866','pre-run key note')
    note=read(path/'KEY_NOTE.json')
    check(sha((path/'score_follow.py').read_bytes())==note['scorer_hash'],'offline scorer changed')
    previous_end=max(utc(freeze['time']),utc(add['utc']),utc(note['utc']))
    for block in ['draft','base','adapter']:
        members=[k for k in sent if ('draft' if rows[k]['stage']=='draft' else rows[k]['model'])==block]
        for k in members:
            row=rows[k];x=sent[k]
            check(utc(x['time_utc'])>=previous_end,k+' out of sequence')
            prompt=render(row,values)
            check(x['prompt']==prompt and x['scale']==int(row['model']=='adapter'),k+' incorrect prompt or model')
            if 'parent' in row:
                check(row['parent'] in events and utc(x['time_utc'])>=utc(events[row['parent']]['end_utc']),k+' dependent event order')
            s=dict(row,prompt=prompt,choices=['Yes','No'])
            if prompt:
                check_request(s,x,v)
                check(token_by_prompt.setdefault(prompt,x['input_ids'])==x['input_ids'],k+' duplicate token mismatch')
                duplicates[row['model'],prompt].append(k)
            if k not in events:continue
            e=events[k]
            check(all(e[field]==x[field] for field in x),k+' dispatch mismatch')
            if prompt:values[k]=check_receipt(s,e,v)
            else:check(e['status']=='blocked' and e['output'] is None,k+' invalid blocked case')
        previous_end=max([previous_end]+[utc(events[k]['end_utc']) for k in members if k in events])
    repeats=[ids for ids in duplicates.values() if len(ids)>1]
    varying=[ids for ids in repeats if len({values[k] for k in ids})>1]
    comparisons=defaultdict(Counter)
    for k,r in rows.items():
        if r['o']!=0:continue
        k2=k[0]+'1'+k[2:]
        a,b=values[k],values[k2]
        status='unresolved' if None in (a,b) else 'same' if a==b else 'different'
        shared='same_prior'
        if 'parent' in r and values[r['parent']]!=values[rows[k2]['parent']]:shared='different_prior'
        comparisons['/'.join([r['stage'],r['model'],shared])][status]+=1
    return dict(planned=len(rows),dispatched=len(dispatch),recorded=len(eventlist),
                statuses=Counter(e['status'] for e in eventlist),vocabulary_checked=model is not None,
                input_tokens=sum(len(e.get('input_ids',[])) for e in eventlist),
                output_tokens=sum(len(e.get('receipt',{}).get('tokens',[])) for e in eventlist),
                active_wall_seconds=intervals(eventlist),events_digest=sha((path/'events.jsonl').read_bytes()),
                switches=tests,engineering_calls=3*len(tests),unique_model_prompt_pairs=len(duplicates),
                duplicate_groups=repeats,duplicate_groups_with_differing_decisions=varying,
                answer_order_comparison=dict(comparisons))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--model',type=Path)
    p.add_argument('--partial',action='store_true')
    a=p.parse_args()
    print(json.dumps(audit_follow(a.root,a.model,a.partial),indent=2,sort_keys=True,allow_nan=False))
