"""Recheck output layout, roundtrip determinism and a deliberately corrupted permutation."""
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
from io import StringIO
import json,sys
import convert_seed0 as c
import numpy as np
src=Path(sys.argv[1]) if len(sys.argv)>1 else c.HERE.parent/'adapter'
out=Path(sys.argv[2]) if len(sys.argv)>2 else c.HERE
file=out/'soo-seed0.gguf'
manifest=json.loads((out/'soo-seed0.json').read_text())
c.must(manifest['gguf_sha256']==c.sha(file),'Checksum mismatch')
w=c.source(src)
c.verify(w,file)
d={t.name:t.data for t in c.gguf.GGUFReader(str(file)).tensors}
projs=('q','v')
nonzero={p:[i for i in range(32) if np.any(d[f'blk.{i}.attn_{p}.weight.lora_b'])] for p in projs}
rng=np.random.default_rng(20261210)
x=rng.normal(size=(4,4096)).astype('f4')
e=[]
for i in range(32):
    for p in projs:
        s=f'base_model.model.model.layers.{i}.self_attn.{p}_proj.lora_'
        g=f'blk.{i}.attn_{p}.weight.lora_'
        a=(x@w[s+'A.weight'].T)@w[s+'B.weight'].T
        b=(x@d[g+'a'].T)@d[g+'b'].T
        if p=='q': b=b.reshape(4,32,64,2).transpose(0,1,3,2).reshape(4,4096)
        e.append(float(np.max(np.abs(a-b))))
c.must(max(e)<1e-6,'Factor product verification failed')
with TemporaryDirectory() as tmp:
    tempdir=Path(tmp)
    with redirect_stdout(StringIO()): c.run(src,tempdir)
    t=tempdir/'soo-seed0.gguf'
    c.must(c.sha(t)==c.sha(file),'Repeat conversion mismatch')
    gg=c.gguf.GGUFReader(str(t),mode='r+')
    q=next(z for z in gg.tensors if z.name.endswith('_q.weight.lora_b') and np.any(z.data))
    q.data[:]=q.data[::-1].copy()
    gg.data.flush()
    rejection=None
    try: c.verify(w,t)
    except ValueError as err: rejection=str(err)
    c.must(rejection and q.name in rejection,'Failed permutation rejection test')
print(json.dumps(dict(adapter_gguf_sha256=c.sha(file),nonzero_B_indices=nonzero,verification='Conversion and matrix-layout diagnostics only. No full-model inference.',regenerated_gguf_identical=True,wrong_query_order_rejected=rejection,seed=20261210,random_test_vectors=4,projection_count=len(e),max_factor_product_difference=max(e)),indent=2))
