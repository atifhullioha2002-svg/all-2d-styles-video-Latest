import json,os,urllib.request,time
def ask(parts,models=('gemini-flash-latest','gemini-3.8-flash','gemini-3.5-flash','gemini-2.5-flash'),tries=3):
  body={"contents":[{"parts":parts}],"generationConfig":{"temperature":0}}
  for t in range(tries):
    for m in models:
      try:
        req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key="+os.environ['GEMINI_API_KEY'],data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        r=json.load(urllib.request.urlopen(req,timeout=590))
        return ''.join(x.get('text','') for x in r['candidates'][0]['content']['parts'])
      except Exception as e: print('fail',m,e)
    time.sleep(20)
  raise SystemExit('all failed')
