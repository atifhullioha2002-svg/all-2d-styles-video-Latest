import json,base64,os,sys,urllib.request
key=os.environ['GEMINI_API_KEY']
a=base64.b64encode(open(sys.argv[1],'rb').read()).decode()
p=sys.argv[2] if len(sys.argv)>2 else "Transcribe this audio word for word, verbatim, in Roman Urdu (Latin letters). Write English words as English. Do not summarize or fix anything. Output only the transcript."
body={"contents":[{"parts":[{"inlineData":{"mimeType":"audio/mp3","data":a}},{"text":p}]}],"generationConfig":{"temperature":0}}
req=urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models/"+os.environ.get("TMODEL","gemini-3.8-flash")+":generateContent?key="+key,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
r=json.load(urllib.request.urlopen(req,timeout=590))
print(''.join(x.get('text','') for x in r['candidates'][0]['content']['parts']))
