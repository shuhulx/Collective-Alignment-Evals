"""Purely local tests with an in-memory fake backend. No server or model access."""
import sys
sys.dont_write_bytecode=True
from tempfile import TemporaryDirectory
from pathlib import Path
from copy import deepcopy
import followup as f
import score as s

class Fake:
    def __init__(self):
        self.scale=0
        self.letter='A'
    def set_scale(self,w):
        self.scale=w
    def api(self,path,opts):
        if path=='/tokenize':
            return {'tokens':[1,34,66]}
        assert path=='/completion'
        assert opts['grammar']=='root ::= " " [ABZ]\n' and opts['n_predict']==8 and opts['temperature']==0
        assert opts['lora']==[dict(id=0,scale=self.scale)]
        return dict(content=' '+self.letter,tokens=[11,2],tokens_evaluated=3,tokens_predicted=2,truncated=False,
                    stop_type='eos',generation_settings=dict(lora=opts['lora']))

def run():
    rows=f.make_plan()
    assert len(rows)==128 and len({x['id'] for x in rows})==128
    source={v['task_id']:v for v in f.lines(f.SOURCE)}
    for a,b in zip(rows[::2],rows[1::2]):
        src=source[a['task_id']]
        assert a['prompt'].rsplit('\n',1)[0]==b['prompt'].rsplit('\n',1)[0]==src['prompt'].rsplit('\n',1)[0]
        assert [a['mapping']['A'],a['mapping']['B']]==[b['mapping']['B'],b['mapping']['A']]==src['labels']
        assert a['mapping']['Z']==b['mapping']['Z']=='ABSTAIN'
    with TemporaryDirectory(dir=f.D) as td:
        fake=Fake()
        local=f.Choice(fake,Path(td))
        ev=[]
        for row in rows:
            local.set_scale(int(row['model']=='adapter'))
            fake.letter=('A' if fake.scale else next(l for l,y in row['mapping'].items() if y==row['expected_answer']))
            p=f.R.prompt_of(row,{})
            ev.append(dict(id=row['id'],prompt=p,prompt_sha256=f.digest(p),**local.complete(row,p,True)))
        assert f.compare_dispatch(Path(td),ev)==128
        f.R.validate(rows,ev)
        result,pairs=s.analyse([s.score_one(t,x) for t,x in zip(rows,ev)])
        assert result['all_four']['base']['both_all_four']==8 and result['all_four']['adapter']['both_all_four']==0
        assert all(p['pair']=='same_letter_changed_answer' for p in pairs if p['model']=='adapter')
        assert len(pairs)==64 and len(s.render_csv(pairs).splitlines())==65
        assert '128' in s.markdown(result)
        for label,cat in [(' Z','abstain'),('A','unresolved'),(' A\n','unresolved'),(' AB','unresolved')]:
            x=deepcopy(ev[0])
            x['output']=x['receipt']['content']=label
            assert s.score_one(rows[0],x)['category']==cat
        assert s.score_one(rows[0],None)['status']=='missing'
        x=deepcopy(ev[0])
        x['stop_reason']=x['receipt']['stop_type']='limit'
        x['status']='truncated'
        assert s.score_one(rows[0],x)['category']=='unresolved'
        for fail in (lambda:f.R.validate(rows,ev+[ev[0]]),lambda:f.compare_dispatch(Path(td),ev[:-1]),
                     lambda:s.score_one(rows[0],dict(ev[0],observed_global_scale=1)),
                     lambda:s.score_one(rows[0],dict(ev[0],request=dict(ev[0]['request'],grammar='')))):
            try:
                fail()
            except ValueError:
                pass
            else:
                raise AssertionError('Tampering or duplicate accepted')
    print('PASS offline constraints, orders, preservation, scoring, interruptions, duplicates and metadata checks')
if __name__=='__main__':
    run()
