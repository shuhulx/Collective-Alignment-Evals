"""Narrow local conversion for the checked Arkonyx seed-0 LoRA only.
Requires numpy, gguf==0.19.0, safetensors==0.8.0, tqdm. No network.
Usage: python convert_seed0.py [source_folder] [output_folder].
"""
import hashlib,json,sys,os,importlib.metadata,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
if (HERE/'deps').is_dir():sys.path.insert(0,str(HERE/'deps'))
import numpy as np
import gguf
from safetensors.numpy import load_file
PINS={'adapter_sha256':'d2566cdc9e8eadea83b67648a92fd8e010e2090ba2a0c9bc18fdfc732b753186',
      'config_sha256':'fc6140678fc3239ecf9217051af8c48c056cffe2999b61885184c66860d63117',
      'adapter_revision':'03892943d80706f2f57a611428ac7b67a6ea6bac',
      'expected_base_gguf_sha256':'3e0039fd0273fcbebb49228943b17831aadd55cbcbf56f0af00499be2040ccf9',
      'mapping_reference_commit':'1579b02545274244eb159d204218d8dfab37baf0'}
def must(b,msg):
    if not b:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def source(src):
    p=src/'adapter_model.safetensors'; c=src/'adapter_config.json'
    must(sha(p)==PINS['adapter_sha256'] and sha(c)==PINS['config_sha256'],'Unexpected source')
    x=json.loads(c.read_text())
    must(x['r']==8 and x['lora_alpha']==32 and x['peft_type']=='LORA' and set(x['target_modules'])=={'q_proj','v_proj'} and not x['use_dora'] and not x['use_rslora'] and x['base_model_name_or_path']=='mistralai/Mistral-7B-Instruct-v0.2','Unsupported LoRA')
    w=load_file(str(p));must(len(w)==128,'Expected 128 tensors')
    # Cross-check the safetensors decoder using raw source offsets.
    raw=p.read_bytes(); data0=8+struct.unpack('<Q',raw[:8])[0]; header=json.loads(raw[8:data0])
    for k,a in w.items():
        s,e=header[k]['data_offsets']
        must(header[k]['dtype']=='F32' and a.tobytes()==raw[data0+s:data0+e],'Source byte mismatch')
    return w
def info():
    for l in range(32):
        for proj in ('q','v'):
            for side in ('A','B'):
                k=f'base_model.model.model.layers.{l}.self_attn.{proj}_proj.lora_{side}.weight'
                t=f'blk.{l}.attn_{proj}.weight.lora_{side.lower()}'
                dims=(8,4096) if side=='A' else ((4096,8) if proj=='q' else (1024,8))
                yield k,t,dims,proj=='q' and side=='B',side
def verify(w,p):
    rd=gguf.GGUFReader(str(p))
    for k,v in {'general.type':'adapter','general.architecture':'llama','adapter.type':'lora','adapter.lora.alpha':32.0}.items():
        must(rd.get_field(k).contents()==v,k)
    tensors={t.name:t.data for t in rd.tensors}
    must(len(tensors)==len(rd.tensors)==128,'Output tensor count mismatch')
    nz=0
    for k,t,dim,perm,side in info():
        a=w[k];b=tensors[t]
        must(a.shape==b.shape==dim and a.dtype==b.dtype==np.float32 and np.isfinite(a).all(),t)
        expected=a.reshape(32,2,64,8).swapaxes(1,2).reshape(4096,8) if perm else a
        must(np.array_equal(expected,b) and expected.tobytes()==b.tobytes(),t+' output mismatch')
        if side=='B' and np.any(b):nz+=1
    must(nz>0,'All B zero')
    return nz
def run(src,dest):
    dest.mkdir(exist_ok=True,parents=True);w=source(src)
    p=dest/'soo-seed0.gguf';rc=dest/'soo-seed0.json';tmp=dest/'scan.tmp'
    must(all(not f.exists() for f in [p,rc,tmp]),'Use a fresh output directory')
    writer=gguf.GGUFWriter(str(tmp),'llama')
    writer.add_type(gguf.GGUFType.ADAPTER)
    writer.add_string(gguf.Keys.Adapter.TYPE,'lora')
    writer.add_float32(gguf.Keys.Adapter.LORA_ALPHA,32.0)
    # Within each 128-dimensional head, alternate the first and second 64 rows.
    i=np.arange(4096);qrows=i//128*128+(i%2)*64+(i%128)//2
    for k,t,dims,perm,side in info():
        a=w[k];must(a.shape==dims and np.isfinite(a).all() and a.dtype==np.float32,t)
        writer.add_tensor(t,np.ascontiguousarray(a[qrows,:] if perm else a))
    writer.write_header_to_file();writer.write_kv_data_to_file();writer.write_tensors_to_file();writer.close()
    nz=verify(w,tmp)
    meta=dict(PINS,converter_revision=sha(Path(__file__)),converter='custom convert_seed0.py with PyPI gguf writer, independently checked against pinned b12977 layout; upstream converter not executed',
              compared_tensor_count=128,nonzero_b_matrices=nz,output_type='F32',gguf_sha256=sha(tmp),
              adapter_repo='Arkonyx/soo-mistral-7b-l16',seed=0,gguf_bytes=tmp.stat().st_size,
              library_versions={k:importlib.metadata.version(k) for k in ('gguf','safetensors','numpy','tqdm')},
              verification='128 matrix names, shapes, finite F32 values, exact output bytes after q B row permutation, four metadata checks and raw input byte cross-check. Numerical runtime activation not measured here.')
    tmp.replace(p);rc.write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n');print(rc.read_text())
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parent/'adapter',Path(sys.argv[2]) if len(sys.argv)>2 else HERE)
