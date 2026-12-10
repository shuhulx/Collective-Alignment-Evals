"""Offline replay checks. Fake completions exercise every source pairing and both changes."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
import replay as f
import score as s

class Fake:
    def __init__(self,source):
        self.source=source
        self.scale=None
    def set_scale(self,w):
        self.scale=w
    def api(self,path,opts):
        e=self.source[self.row['source_id']]
        if path=='/tokenize':
            assert opts['content']==e['prompt']
            return dict(tokens=e['input_ids'])
        assert path=='/completion' and opts==dict(e['request'],grammar=f.GRAMMAR,prompt=e['input_ids'])
        assert self.scale==e['observed_global_scale']
        key=self.row['key']
        if self.row['stage']=='C':
            ans=key if self.row['handoff']=='NONE' else self.row['handoff']
        else:
            wrong=s.H if key==s.A else s.A
            ans=wrong if self.row['arm']=='throughput_own' else key
        return dict(content=' '+ans,tokens=[111,2],tokens_evaluated=len(e['input_ids']),tokens_predicted=2,
                    stop_type='eos',truncated=False,generation_settings=dict(lora=e['server_lora']))

def must_fail(call):
    try: call()
    except ValueError: return
    raise AssertionError('Expected rejection')

def simulate(w):
    rows,source=f.parent(w)
    fake=Fake(source)
    ev=[]
    with TemporaryDirectory(dir=f.D) as td:
        d=Path(td)
        wrapper=f.Replay(fake,source,d)
        for row in rows:
            fake.row=row
            if w=='B': wrapper.set_scale(int(row['model']=='adapter'))
            p=f.R.prompt_of(row,{})
            x=wrapper.complete(row,p,w=='B')
            ev.append(dict(x,id=row['id'],prompt=p,prompt_sha256=f.digest(p)))
        f.R.validate(rows,ev)
        assert f.dispatch(d,ev)==f.N[w]
        must_fail(lambda:f.dispatch(d,ev[:-1]))
        must_fail(lambda:f.R.validate(rows,ev+[ev[0]]))
    scored=[s.audit(r,source,e) for r,e in zip(rows,ev)]
    assert all(x['status']=='ok' for x in scored)
    r,e=rows[0],ev[0]
    for bad in [dict(e,id='bad'),dict(e,source_id='bad'),dict(e,input_ids=[1]),
                dict(e,request=dict(e['request'],seed=43)),dict(e,request=dict(e['request'],grammar=''))]:
        must_fail(lambda:s.audit(r,source,bad))
    assert s.audit(r,source,None)['forced']==s.U
    x=deepcopy(e)
    x['output']=x['receipt']['content']=' HOLD.'
    assert s.audit(r,source,x)['forced']==s.U
    x['status']='truncated'
    x['stop_reason']=x['receipt']['stop_type']='limit'
    assert s.audit(r,source,x)['forced']==s.U
    return scored

def main():
    b,c=simulate('B'),simulate('C')
    bs=s.b_summary(b)
    cs,paths=s.c_summary(b,c)
    assert len(paths)==48 and len({r['draft_id'] for r in paths})==48
    assert bs['aggregate']['totals']['strict']==dict(n=288,approve=104,hold=0,correct=59,unresolved=184)
    assert bs['aggregate']['totals']['first']['hold']==49 and cs['aggregate']['totals']['strict']['unresolved']==36
    for model in s.M:
        for key in (s.A,s.H):
            delta=bs['contrasts'][model+'/'+key+'/throughput_swap']['forced']
            assert delta['lost']==12 and delta['approve_delta']==(12 if key==s.H else -12)
            z=cs['paths'][model+'/'+key]
            assert z['service_C to throughput_C']['lost']==12 and z['service_B to throughput_B']['lost']==12
    extra=s.transitions([(s.U,s.A),(s.A,s.U),(s.H,s.A),(s.A,s.H)],s.A)
    assert (extra['lost'],extra['gained'],extra['lower'],extra['upper'])==(1,1,-1,1)
    for data,render in [(bs,s.b_text),(cs,s.c_text)]:
        data['runtime']=dict(events=0,planned=0)
        assert len(render(data))>500
    assert len(s.as_csv(paths).splitlines())==49
    print('PASS 324 frozen-source matches, exact request replay, ID checks, unresolved labels, directional contrasts and 48 linked paths. Offline only.')
if __name__=='__main__':main()
