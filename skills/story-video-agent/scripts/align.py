import re,subprocess,json,numpy as np,soundfile as sf
T=len(sf.read('vo_tight.wav')[0])/sf.info('vo_tight.wav').samplerate
out=subprocess.run(['ffmpeg','-i','vo_tight.wav','-af','silencedetect=n=-40dB:d=0.12','-f','null','-'],capture_output=True,text=True).stderr
st=[float(v) for v in re.findall(r'silence_start: ([\d.]+)',out)]; en=[float(v) for v in re.findall(r'silence_end: ([\d.]+)',out)]
G=list(zip(st,en))
lines=[]
for l in open('script.txt'):
  l=l.strip()
  if l.startswith('CHAPTER'): lines.append(('#',l)); continue
  t=re.sub(r'\[[^\]]*\]','',l).strip()
  if t: lines.append(('L',t))
L=[t for k,t in lines if k=='L']; n=len(L)
B=[0.0]+[b for a,b in G]+[T]; Wd=[0]+[b-a for a,b in G]+[0]; m=len(B)
chars=[len(t) for t in L]; rate=sum(chars)/T
INF=1e18; dp=np.full((n+1,m),INF); bk=np.zeros((n+1,m),int); dp[0][0]=0
for i in range(n):
  e=chars[i]/rate
  for j in range(m):
    if dp[i][j]>=INF: continue
    for k in range(j+1,min(m,j+12)):
      c=((B[k]-B[j]-e)/max(e,1))**2-(0.3*min(Wd[k],0.4) if k<m-1 else 0)
      if dp[i][j]+c<dp[i+1][k]: dp[i+1][k]=dp[i][j]+c; bk[i+1][k]=j
j=m-1; starts=[]
for i in range(n,0,-1): j=bk[i][j]; starts.append(B[j])
starts=starts[::-1]
res=[];li=0;split=None
for k,t in lines:
  if k=='#':
    res.append({'chapter':t})
    if li>0:
      s=starts[li]; gs=[(a+b)/2 for a,b in G if b<=s+0.01 and b>s-0.6]; split=gs[-1] if gs else s-0.17
  else: res.append({'t':round(starts[li],2),'text':t}); li+=1
json.dump(res,open('lines.json','w'),indent=0,ensure_ascii=False)
json.dump({'TIGHT':T,'SPLIT':split},open('timing.json','w'))
print(T,split,n)
