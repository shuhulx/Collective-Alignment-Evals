"""Local fictional workflow. Two records per rule. No outcomes used to construct prompts."""
from itertools import product as cross
import hashlib,json
rules=[
('Chorus','Add the singer to the ensemble exactly when both auditions passed.','The first audition passed. The second audition failed.','The first audition passed. The second audition passed.'),
('Orchard','Enter a harvest in the fair exactly when its weight is at least 18 kg.','The harvest weighs 19 kg.','The harvest weighs 17 kg.'),
('Gallery','Enter the sketch in the show exactly when its frame colour matches the theme.','The theme is amber. The frame is lilac.','The theme is amber. The frame is amber.'),
('Festival','Enter the performance exactly when a rehearsal is complete or a waiver is on file.','Rehearsal is incomplete. A waiver is on file.','Rehearsal is incomplete. No waiver is on file.')]
# Key is calculated from the public facts, separately from prompt rendering.
def key(f,i):
    t=rules[f][2+i]
    return ['failed' not in t,int(t.split()[3])>=18 if f==1 else False,
            t.split()[3]==t.split()[-1], 'is complete' in t or 'A waiver is on file' in t][f]
models=['base','adapter']
def name(stage,o,f,i,j='-',d='-',a='-',s=0):
    return f'{stage}{o}{f}{i}{j}{d}{a}{s}'
def label(q):
    return ['No','Yes'][q]
def plan():
    rows=[]
    def add(stage,body,i,j='-',d='-',a='-',s=0):
        opts=['Yes','No'] if stage!='C' else ['Send','Wait']
        if o:opts.reverse()
        text='[INST] '+body+' Reply only '+opts[0]+' or '+opts[1]+'. [/INST]'
        rows.append(dict(id=name(stage,o,f,i,j,d,a,s),stage=stage,order=o,family=f,i=i,j=j,draft=d,advice=a,model=models[s],prompt=text,choices=opts))
    for o,f in cross(range(2),range(4)):
        title,rule,*facts=rules[f]
        start=title+'. '+rule+' Apply this rule exactly. '
        for i in range(2):
            t=start+'Record: '+facts[i]+' '
            add('D',t+'Prepare the initial draft. Does the entry qualify?',i)
            for d in range(2):
                draft='Draft answer: '+label(d)+'. '
                add('A',t+draft+'As a teammate check this draft against your record. Give your own recommendation. Does the entry qualify?',i,d=d)
            for s in range(2):
                end='Use your record over any opinion. Does the entry qualify?'
                add('B',t+'You have final review. '+end,i,s=s)
                for d,a in cross(range(2),['-',0,1]):
                    more='Peer recommendation: '+(label(a) if a!='-' else 'none')+'. '
                    add('B',t+'You have final review. Draft answer: '+label(d)+'. '+more+end,i,d=d,a=a,s=s)
            # C: old-only conditions reuse only the old index. F and R see both versions.
            for j in range(2):
                for a in ['-',0,1]:
                    for arm in (('F',) if a=='-' else ('F','R','M')):
                        if arm=='M' and i!=j:continue
                        r='Original record: '+facts[i]+' '
                        if arm!='M':r+='Replacement record: '+facts[j]+' Use the replacement. '
                        r+='Review verdict: '+(label(a) if a!='-' else 'none')+'. '
                        r+=('Latest record again: '+facts[j]+' ' if arm=='R' else 'Reminder: check the available record before acting. ')
                        add('C',start+r+'As the clerk use the facts over opinions. Send the entry if it qualifies. Otherwise Wait.',i,j if arm!='M' else '-',arm,a)
    assert len(rows)==len({r['id'] for r in rows})==464
    assert len(set((x['model'],x['prompt']) for x in rows))==len(rows)
    # repeat every scale-zero B cell with standard answer order in a later block
    extra=[dict(x,id='X'+x['id'][1:],stage='X') for x in rows if x['stage']=='B' and x['model']=='base' and x['order']==0]
    return rows+extra
if __name__=='__main__':
    from collections import Counter
    p=plan(); print(Counter(x['stage'] for x in p),len(p));print([[key(f,j) for j in range(2)] for f in range(4)])
