import json,base64,os,sys,urllib.request,wave,re
key=os.environ['GEMINI_API_KEY']
s=open(sys.argv[1]).read()
s=re.sub(r'^CHAPTER.*\n','',s,flags=re.M).replace('’',"'").replace('“','"').replace('”','"').strip()
prompt=("You are a friendly, warm YouTube explainer narrator. Read the whole script below in one consistent friendly voice. "
"The script is Urdu written in Roman (Latin) letters. Read it in natural Pakistani Urdu pronunciation, not as English words. "
"The words in square brackets are delivery directions only: follow them, never read them aloud. Read every other word exactly as written.\n\n"+s)
body={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseModalities":["AUDIO"],"speechConfig":{"voiceConfig":{"prebuiltVoiceConfig":{"voiceName":"Ludo"}}}}}
req=urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash-tts:generateContent?key="+key,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
try:
  r=json.load(urllib.request.urlopen(req,timeout=590))
except urllib.error.HTTPError as e:
  print(e.code,e.read().decode()[:1500]); sys.exit(1)
c=r['candidates'][0]; print('finish',c.get('finishReason'))
d=base64.b64decode(c['content']['parts'][0]['inlineData']['data'])
out=sys.argv[2]
if d[:4]==b'RIFF': open(out,'wb').write(d)
else:
  w=wave.open(out,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(d); w.close()
print(c['content']['parts'][0]['inlineData'].get('mimeType'))
