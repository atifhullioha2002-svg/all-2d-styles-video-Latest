import sherpa_onnx,soundfile as sf,numpy as np,json,sys
import os
d=os.path.expanduser('~/models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8/')
rec=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=d+'encoder.int8.onnx',decoder=d+'decoder.int8.onnx',joiner=d+'joiner.int8.onnx',tokens=d+'tokens.txt',model_type='nemo_transducer',num_threads=2)
x,sr=sf.read(sys.argv[1],dtype='float32')
if sr!=16000:
  import scipy.signal as ss; x=ss.resample_poly(x,16000,sr).astype('float32'); sr=16000
W=[]; step=20
for s0 in range(0,len(x),step*sr):
  st=rec.create_stream(); st.accept_waveform(sr,x[s0:s0+step*sr]); rec.decode_stream(st)
  r=st.result; toks=r.tokens; ts=r.timestamps
  cur=None
  for t,tt in zip(toks,ts):
    if t.startswith(' ') or t.startswith('▁') or cur is None:
      if cur: W.append(cur)
      cur=[t.strip(' ▁'),round(s0/sr+tt,2)]
    else: cur[0]+=t
  if cur: W.append(cur)
json.dump(W,open(sys.argv[2],'w'))
print(' '.join(f'[{t}]{w}' for w,t in W))
