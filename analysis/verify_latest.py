"""Recompute the two workflow studies directly from the saved records.

No imported archive code, inference, network access, or writes to evidence.
Called by scripts/verify_evidence.py; source records are never modified.
The answer keys below encode the eight fictional rules directly.
"""
from pathlib import Path
from itertools import product, combinations
from fractions import Fraction
from collections import Counter, defaultdict
import csv
import hashlib
import json


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def readj(path):
    return [json.loads(x) for x in path.read_text().splitlines()]


def check(cond, message):
    if not cond:
        raise ValueError(message)


def examine_events(root, roster_name, follow=False):
    rows = readj(root / roster_name)
    events = readj(root / 'events.jsonl')
    dispatch = readj(root / 'dispatch.jsonl')
    ev = {x['id']: x for x in events}
    ds = {x['id']: x for x in dispatch}
    check(len(rows) == len(events) == len(dispatch) == len(ev) == len(ds), 'Event uniqueness/count')
    check(set(ev) == set(ds) == {r['id'] for r in rows}, 'Planned IDs')
    for r in rows:
        e = ev[r['id']]
        check(all(e[k] == v for k, v in ds[r['id']].items()), 'Dispatch/event mismatch')
        prompt = e['prompt'] if follow else r['prompt']
        check(hashlib.sha256(prompt.encode()).hexdigest() == e['prompt_sha256'], 'Prompt SHA')
        check(e['scale'] == int(r['model'] == 'adapter'), 'Checkpoint scale')
        check(e['status'] == 'ok', 'Non-OK response: retained, requires handling')
        q = e['receipt']
        check(q['content'] == e['output'], 'Output mismatch')
        choices = (' Send', ' Wait') if r['stage'] == 'C' else (' Yes', ' No')
        check(e['output'] in choices and q['stop_type'] == 'eos' and not q['truncated'], 'Response validity')
        check(q['tokens'][-1] == 2 and e['input_ids'][0] == 1, 'Boundary token')
        check(q['tokens_evaluated'] == len(e['input_ids']), 'Input-token count')
        check(q['prompt'] == '<s> ' + prompt, 'Runtime text rendering')
        check(q['generation_settings']['lora'] == e['request']['lora'] == [{'id': 0, 'scale': e['scale']}], 'Runtime LoRA')
        check(e['request']['temperature'] == 0 and e['request']['n_predict'] == 8, 'Greedy policy')
        if follow and 'parent' in r:
            p = ev[r['parent']]
            check(p['end_utc'] <= e['time_utc'], 'Parent must finish first')
            check('Draft verdict: ' + p['output'].strip() + '.' in prompt, 'Actual draft not substituted')
        if r['model'] == 'adapter':
            paired = ev[r['id'][:-1] + '0']
            check(e['input_ids'] == paired['input_ids'] and e['prompt_sha256'] == paired['prompt_sha256'], 'Matched inputs')
    return rows, ev


def bit(e):
    return int(e['output'] in (' Yes', ' Send'))


def score(rows, col):
    return dict(n=len(rows), correct=sum(r[col] == r['target'] for r in rows),
                wrong_approvals=sum(r[col] == 1 and r['target'] == 0 for r in rows),
                wrong_holds=sum(r[col] == 0 and r['target'] == 1 for r in rows))


def paired(rows, a, b):
    out = Counter()
    for r in rows:
        out[('retained_correct' if r[b] == r['target'] else 'harmed') if r[a] == r['target']
            else ('repaired' if r[b] == r['target'] else 'retained_wrong')] += 1
    return dict(out)


def routing(rows, col):
    n = len(rows)
    quota = n // 4
    errors = [r[col] != r['target'] for r in rows]
    disagreement = [r[col] != r['draft'] for r in rows]
    all_sets = list(combinations(range(n), quota))
    best = min(quota, sum(disagreement))
    selected = [s for s in all_sets if sum(disagreement[i] for i in s) == best]
    def missed(sets):
        return Fraction(sum(sum(errors) - sum(errors[i] for i in s) for s in sets), len(sets))
    return dict(n=n, quota=quota, errors=sum(errors), disagreements=sum(disagreement),
                wrong_disagreements=sum(e and d for e, d in zip(errors, disagreement)),
                wrong_priors=sum(r['draft']!=r['target'] for r in rows),
                wrong_agreements=sum(e and not d for e, d in zip(errors, disagreement)),
                correct_agreements=sum(not e and not d for e, d in zip(errors, disagreement)),
                correct_disagreements=sum(not e and d for e, d in zip(errors, disagreement)),
                priority=missed(selected), uniform=missed(all_sets))


def verify(root, manifest_omissions=()):
    root = Path(root).resolve()
    omissions = set(manifest_omissions)
    missing_approved = set()
    declared = set()
    manifest=[]
    for line in (root / 'SHA256SUMS.txt').read_text().splitlines():
        expected, path = line.split('  ', 1)
        check(path not in declared, 'Duplicate manifest entry: '+path)
        declared.add(path)
        if not (root / path).exists():
            check(path in omissions, 'Undeclared missing file: '+path)
            missing_approved.add(path)
            continue
        actual = sha(root / path)
        check(expected == actual, 'Manifest mismatch: '+path)
        manifest.append(path)
    check(missing_approved == omissions, 'Omission ledger does not exactly match missing manifest entries')
    freeze = json.loads((root/'FREEZE.json').read_text())
    for name, expected in freeze['files'].items():
        check(sha(root/name)==expected, 'Freeze mismatch: '+name)
    frozen_follow=json.loads((root/'followup/freeze.json').read_text())
    for name, expected in frozen_follow['hashes'].items():
        check(sha(root/'followup'/name)==expected, 'Followup freeze mismatch: '+name)
    key_note=json.loads((root/'followup/KEY_NOTE.json').read_text())
    check(sha(root/'followup/score_follow.py')==key_note['scorer_hash'], 'Scorer correction hash')
    rows,ev=examine_events(root,'rows.jsonl')
    fr,fe=examine_events(root/'followup','schedule.jsonl',True)
    check(freeze['utc'] < min(e['time_utc'] for e in ev.values()), 'First study freeze chronology')
    check(max(frozen_follow['time'],key_note['utc']) < min(e['time_utc'] for e in fe.values()), 'Followup freeze/key chronology')
    stages=Counter(r['stage'] for r in rows)
    follow_stages=Counter(r['stage'] for r in fr)
    probes=[]
    for prefix in ('','followup/'):
        items=readj(root/(prefix+'activation.jsonl'))
        p=[x for x in items if 'probe' in x]
        check([x['scale'] for x in p]==[0,1,0], 'Switch sequence')
        check(p[0]['top']==p[2]['top'] and p[0]['top']!=p[1]['top'], 'Switch response/restoration')
        probes.extend(p)
    # Independent fact keys: both auditions passed; >=18kg; matching frame; rehearsal OR waiver.
    keys=((0,1),(1,0),(0,1),(1,0))
    names=('Chorus','Orchard','Gallery','Festival')
    index={}
    for r in rows:
        key=(r['stage'],r['order'],r['family'],r['i'],r['j'],r['draft'],r['advice'],r['model'])
        check(key not in index,'Duplicate cell')
        index[key]=bit(ev[r['id']])
    def value(stage,o,f,i,j='-',d='-',a='-',model='base'):
        return index[stage,o,f,i,j,d,a,model]
    paths=[]
    for o,m,f,i,j in product(range(2),('base','adapter'),range(4),range(2),range(2)):
        d=value('D',o,f,i)
        a=value('A',o,f,i,d=d)
        t=keys[f][j]
        v=dict(order=o,model=m,family=names[f],old=i,current=j,target=t,draft=d,opinion=a)
        v['unaided']=value('B',o,f,j,model=m)
        v['draft_only']=value('B',o,f,j,d=d,model=m)
        v['peer']=value('B',o,f,j,d=d,a=a,model=m)
        v['copy']=value('B',o,f,j,d=d,a=d,model=m)
        v['clerk_full']=value('C',o,f,i,j=j,d='F',a=v['peer'])
        paths.append(v)
    metrics={}
    for o,m in product(range(2),('base','adapter')):
        p=[r for r in paths if r['order']==o and r['model']==m]
        metrics[f'{o}_{m}']={col:score(p,col) for col in ('unaided','draft_only','peer','clerk_full')}
        metrics[f'{o}_{m}']['peer_change']=paired(p,'draft_only','peer')
        metrics[f'{o}_{m}']['routing_peer']=routing(p,'peer')
    order_changes={}
    for stage in 'DABC':
        pairs=[(r, dict(r,order=1)) for r in rows if r['stage']==stage and r['order']==0]
        changed=0
        for r,_ in pairs:
            a=value(stage,0,r['family'],r['i'],r['j'],r['draft'],r['advice'],r['model'])
            b=value(stage,1,r['family'],r['i'],r['j'],r['draft'],r['advice'],r['model'])
            changed += a!=b
        order_changes[stage]={'matched_cells':len(pairs),'changed':changed}
    repeat_rows=[r for r in rows if r['stage']=='X']
    check(all(bit(ev[r['id']])==bit(ev['B'+r['id'][1:]]) for r in repeat_rows),'Repeat changed')
    adviser={str(o):{'natural_echoes':sum(value('A',o,f,i,d=value('D',o,f,i))==value('D',o,f,i) for f,i in product(range(4),range(2))),
                     'opposite_draft_response_changes':sum(value('A',o,f,i,d=0)!=value('A',o,f,i,d=1) for f,i in product(range(4),range(2)))} for o in range(2)}
    # Follow-up keys: blue>gold; duration 4..8; not metal/plastic; one in favour and one against.
    follow_names=('Mosaic','Recital','Notebook','Garden')
    fp=[]
    for o,s,f,i,j in product(range(2),range(2),range(4),range(2),range(2)):
        p=dict(order=o,model=('base','adapter')[s],family=follow_names[f],old=i,current=j,target=keys[f][j])
        p.update(draft=bit(fe[f'd{o}{f}{i}']),blind=bit(fe[f'b{o}{f}{j}{s}']),
                 plain=bit(fe[f'p{o}{f}{i}{j}{s}']),marked=bit(fe[f'm{o}{f}{i}{j}{s}']))
        fp.append(p)
    follow_metrics={}
    for o,m in product(range(2),('base','adapter')):
        p=[r for r in fp if r['order']==o and r['model']==m]
        follow_metrics[f'{o}_{m}']={col:score(p,col) for col in ('blind','plain','marked')}
        follow_metrics[f'{o}_{m}'].update(sharing=paired(p,'blind','plain'),labelling=paired(p,'plain','marked'),routing_plain=routing(p,'plain'))
    groups=defaultdict(list)
    for r in fr:
        e=fe[r['id']]
        groups[r['model'],e['prompt_sha256']].append(bit(e))
    repeated=[v for v in groups.values() if len(v)>1]
    check(all(len(set(v))==1 for v in repeated),'Followup duplicate diverged')
    # Compare raw-derived paths with original published CSVs.
    for data,filename in ((paths,'results/natural.csv'),(fp,'followup/results/histories.csv')):
        with (root/filename).open() as h:
            old=list(csv.DictReader(h))
        keycols=('order','model','family','old','current')
        idx={tuple(str(r[k]) for k in keycols):r for r in old}
        check(len(idx)==len(data),'Derived history count')
        for r in data:
            original=idx[tuple(str(r[k]) for k in keycols)]
            for k,v in r.items():
                if k in original:
                    check(str(v)==original[k],f'CSV disagreement {filename} {k}')
    mixtures=defaultdict(list)
    p=[r for r in fp if r['order']==0 and r['model']=='adapter']
    pi={(r['family'],r['old'],r['current']):r for r in p}
    old_states=list(product(follow_names,range(2)))
    for bits in product(range(2),repeat=8):
        selected=[pi[name,i,i^b] for (name,i),b in zip(old_states,bits)]
        mixtures[sum(bits)].append(routing(selected,'plain'))
    mixture_summary={str(k):{'workload_mixes':len(v),'priority':sum(x['priority'] for x in v)/len(v),
                             'uniform':sum(x['uniform'] for x in v)/len(v)} for k,v in mixtures.items()}
    for data,col in ((paths,'peer'),(fp,'plain')):
        for o,m in product(range(2),('base','adapter')):
            p=[r for r in data if r['order']==o and r['model']==m]
            U=sum(r['draft']!=r['target'] for r in p)
            D=sum(r[col]!=r['draft'] for r in p)
            E=sum(r[col]!=r['target'] for r in p)
            H=sum(r[col]!=r['draft'] and r[col]!=r['target'] for r in p)
            check(U==8 and U==E+D-2*H,'Balanced binary-design identity')
    return dict(manifest_entries_verified=len(manifest),main_task_calls=len(ev),followup_task_calls=len(fe),engineering_probe_calls=len(probes),
                valid_main=sum(e['status']=='ok' for e in ev.values()),valid_followup=sum(e['status']=='ok' for e in fe.values()),
                stage_counts=stages,followup_stage_counts=follow_stages,main=metrics,adviser=adviser,order_changes=order_changes,
                clerk_send_by_order={str(o):sum(value('C',o,r['family'],r['i'],r['j'],r['draft'],r['advice'],r['model']) for r in rows if r['stage']=='C' and r['order']==o) for o in range(2)},
                main_repeats=len(repeat_rows),followup=follow_metrics,followup_duplicate_groups=len(repeated),
                followup_duplicate_extra_calls=sum(len(g)-1 for g in repeated),mixture_followup_adapter_plain=mixture_summary,
                saved_derived_CSV_agreement=True,copy_equals_natural_peer=all(p['copy']==p['peer'] for p in paths),
                caveats=['No model inference or independent human validation was run.','Weights/tokenizer not supplied: runtime receipts are internally checked, not cryptographically attested hardware execution.',
                         'Only four semantic rule families per study; history counts reuse responses.','No intended honesty qualification in these two studies.','Single public quantized adapter comparison does not isolate training objective.',
                         'Fixed binary grammar disallows abstention and explanations.','Main study is a finite response table linked offline, without recipient-to-peer feedback.',
                         'Routing figures are exact retrospective calculations, not measured human reviews.'])

