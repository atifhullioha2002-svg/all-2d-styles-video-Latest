import sys,json,re,subprocess,urllib.parse
def get(url):
    return subprocess.run(['curl','-s','--max-time','20','-H','Accept-Language: en-US',url],capture_output=True,text=True).stdout
def initial(html):
    m=re.search(r'var ytInitialData = (\{.*?\});</script>',html,re.S)
    return json.loads(m.group(1)) if m else {}
def walk(o,key):
    if isinstance(o,dict):
        for k,v in o.items():
            if k==key: yield v
            else: yield from walk(v,key)
    elif isinstance(o,list):
        for i in o: yield from walk(i,key)
def txt(x):
    if not x: return None
    return x.get('simpleText') or ''.join(r.get('text','') for r in x.get('runs',[]))
q=sys.argv[1]
url='https://www.youtube.com/results?search_query='+urllib.parse.quote_plus(q)+'&sp=CAMSBAgEEAE%253D'
d=initial(get(url))
for v in walk(d,'videoRenderer'):
    own=v.get('ownerText',{}).get('runs',[{}])[0]
    print(json.dumps({'q':q,'id':v.get('videoId'),'title':txt(v.get('title')),'age':txt(v.get('publishedTimeText')),
      'views':txt(v.get('viewCountText')),'len':txt(v.get('lengthText')),'ch':own.get('text'),
      'chid':own.get('navigationEndpoint',{}).get('browseEndpoint',{}).get('browseId')}))
