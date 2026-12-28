"""Append-only public CC0 metadata. No audio, no Android data, no user queries."""
import concurrent.futures, hashlib, html, json, os, re, sys, time, unicodedata
from pathlib import Path
from urllib.parse import quote,unquote,urlsplit
from urllib.request import urlopen,Request
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parent
P=ROOT/'v1'; IDX=P/'index.json'; INV=ROOT/'inventory.json'
ARCHIVE='https://archive.org/advancedsearch.php?q=collection%3Anetlabels+AND+mediatype%3Aaudio+AND+licenseurl%3A%28%22https%3A%2F%2Fcreativecommons.org%2Fpublicdomain%2Fzero%2F1.0%2F%22+OR+%22http%3A%2F%2Fcreativecommons.org%2Fpublicdomain%2Fzero%2F1.0%2F%22%29+AND+format%3A%22VBR+MP3%22&fl%5B%5D=identifier&fl%5B%5D=licenseurl&sort%5B%5D=publicdate+desc&rows=10000&page=1&output=json'
COMMONS='https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2&generator=categorymembers&gcmtype=file&gcmlimit=100&prop=imageinfo&iiprop=url%7Cmime%7Cextmetadata%7Csize&iiextmetadatafilter=LicenseShortName%7CLicenseUrl%7CArtist%7CObjectName&gcmtitle=Category%3AElectronic+music+from+Free+Music+Archive'
STYLES=['Electronic','Jazz','Rock','Blues','Country','Ambient','Dance','Instrumental','Hip hop','International','Experimental','IDM','Easy listening','Classical','Pop','Folk']
RAW='https://raw.githubusercontent.com/SoundSafari/CC0-1.0-Music/main/'
WEB='https://github.com/SoundSafari/CC0-1.0-Music/blob/main/'
CC=re.compile(r'https?://creativecommons\.org/publicdomain/zero/1\.0/(deed\.[a-zA-Z_-]+/?)?')
ID=re.compile('[a-zA-Z0-9_-][a-zA-Z0-9_.-]{1,160}')
BAD=re.compile(r'\b(ring ?tones?|notification|alarm|recorder|test tone|recordings?|lecture|audiobook|fieldrecording|poetry|speech|interview|radio drama|voicemail|podcasts?|sound effects?|voice|voice notes?|spoken|radio show|sample pack|loop|soundscape|prank|dictation|storytelling|narration|telephone|ringback|ptt|sms|fma overlords|microphone|noise sample|sfx|ses kaydi|zil sesi|bildirim|konusma kaydi|sesli kitap|deneme|ses testi|intro|outro|whatsapp)\b')
def require(c,why):
 if not c:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def pack(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def load(p):return json.loads(p.read_bytes())
def store(p,data):
 b=pack(data);tmp=p.with_suffix('.part');tmp.write_bytes(b);require(tmp.read_bytes()==b,'write failed');tmp.replace(p)
def norm(s):return ' '.join(''.join(c if c.isalnum() else ' ' for c in unicodedata.normalize('NFD',s.lower().replace('ı','i')) if unicodedata.category(c)!='Mn').split())
def key(r):return norm(r[0]),norm(r[1])
def clean(x):return ' '.join(re.sub('<[^>]*>',' ',html.unescape(str(x or ''))).split())[:135].strip()
def valid(r):
 if not isinstance(r,list) or len(r)!=6 or not all(isinstance(s,str) and s.strip() and not re.search(r'[<>\x00-\x1f\x7f\u202a-\u202e]',s) for s in r[:5]):return False
 t,a,u,p,g,n=r
 if max(len(t),len(a),len(g))>160 or max(len(u),len(p))>1500 or not isinstance(n,int) or any(c in u+p for c in ['?','\\','#']) or not all(key(r)):return False
 x=urlsplit(u);path=unquote(x.path)
 if not x.hostname or x.username or x.password or x.port is not None or not all(c.isascii() for c in u) or re.search(r'%(?![0-9A-Fa-f]{2})',u):return False
 if '..' in path or '%' in path or '\\' in path or re.search(r'[\x00-\x20]',u) or re.search(r'[\x00-\x1f]',path) or re.search(r'youtube\.|youtu\.be|ytimg\.',u+p,re.I):return False
 if u.startswith(RAW):return p==WEB+u[len(RAW):] and bool(re.fullmatch(r'(freemusicarchive\.org|chosic\.com|freepd\.com)/[^/]+\.mp3',u[len(RAW):])) and n==0
 if not 75<=n<=900:return False
 if u.startswith('https://archive.org/download/') and re.fullmatch('/download/[a-zA-Z0-9_-][a-zA-Z0-9_.-]{1,160}/[^/]+[.]mp3',path):return p=='https://archive.org/details/'+path.split('/')[2]
 return u.startswith('https://upload.wikimedia.org/wikipedia/commons/') and u.lower().endswith(('.ogg','.mp3')) and p.startswith('https://commons.wikimedia.org/wiki/')
def get(url):
 require(url.startswith(('https://archive.org/metadata/','https://commons.wikimedia.org/w/api.php?', 'https://archive.org/advancedsearch.php?')),'not metadata')
 with urlopen(Request(url,headers={'Accept':'application/json','User-Agent':'RadioZel/2.2 (metadata; izelakademi.com)'}),timeout=14) as res:
  require(res.geturl()==url and res.headers.get_content_type()=='application/json','unexpected endpoint');return json.loads(res.read(4000000))
def read_all():
 idx=load(IDX);rows=[];require(idx['v']==1 and idx['license']=='CC0-1.0' and idx['revision']>0,'version')
 for b in idx['pages']:
  h=b['sha256'];require(re.fullmatch('[a-f0-9]{64}',h),'hash format');data=(P/(h+'.json')).read_bytes();require(sha(data)==h,'corrupt page');page=json.loads(data);require(len(page)==b['count'] and 0<len(page)<=500 and all(map(valid,page)),'invalid row');rows.extend(page)
 require(0<len(rows)==idx['count']<=60000 and len(set(r[2] for r in rows))==len(rows) and len({key(r) for r in rows})==len(rows),'count or duplicate');return idx,rows
def append(prev,rows):
 require(rows and all(map(valid,rows)) and prev['count']+len(rows)<=60000,'no publishable batch or capacity exceeded')
 index=dict(prev);index['pages']=prev['pages'].copy()
 for start in range(0,len(rows),500):
  part=rows[start:start+500];data=pack(part);digest=sha(data);target=P/(digest+'.json')
  if not target.exists():store(target,part)
  require(sha(target.read_bytes())==digest,'wrong page');index['pages'].append({'sha256':digest,'count':len(part)})
 require(len(index['pages'])<=200,'repack needed');index['revision']+=1;index['count']+=len(rows);store(IDX,index);return index
def seed(folder):
 require(not IDX.exists(),'refusing to overwrite an existing index');P.mkdir(exist_ok=True)
 base=load(folder/'s.json');rows=load(folder/'catalog.json');ids=load(folder/'known.json');require(len(base)==4567 and len(rows)>1000 and len(ids)>500,'incomplete baseline')
 inv={'ids':sorted(ids),'cursors':{},'day':0,'baseKeys':sorted({sha(pack(key(r))) for r in base}),'baseUrls':sorted({sha((r[2] if r[2].startswith('https:') else RAW+r[2]).encode()) for r in base})}
 store(INV,inv);append({'v':1,'license':'CC0-1.0','revision':0,'count':0,'pages':[]},rows);read_all()
def candidate(title,artist,u,p,genre,n):
 a=clean(artist);t=clean(title);t=re.sub(r'\.(ogg|mp3)$','',t,flags=re.I);t=t.removeprefix(a+' - ');t=re.sub(r'^\d{1,3}[ ._-]+','',t).strip();r=[t,a,u,p,genre,int(n)]
 if valid(r) and len(t)>1 and not t.isdigit() and not BAD.search(norm(' '.join([t,a,genre,unquote(u)]))) and not re.fullmatch(r'(track|audio|untitled|tmp|test|pista)( [0-9]+)?',norm(t)):return r
def album(k,o):
 m=o['metadata'];require(m.get('identifier')==k and 'files' in o,'different album')
 if not CC.fullmatch(str(m.get('licenseurl'))) or 'netlabels' not in m['collection'] or m.get('access-restricted-item') or m.get('mediatype')!='audio' or BAD.search(norm(str(m.get('subject',''))+' '+str(m.get('title','')))):return
 for f in o['files']:
  name=f.get('name','')
  if not name.endswith('.mp3') or '/' in name or f.get('private'):continue
  try:
   if not 250000<=int(f.get('size',0))<=40000000:continue
   n=0
   for v in str(f.get('length',0)).split(':'):n=n*60+float(v)
   row=candidate(f.get('title') or name,f.get('artist') or m.get('creator') or 'Internet Archive','https://archive.org/download/'+k+'/'+quote(name,safe='*').replace('~','%7E'),'https://archive.org/details/'+k,'Netlabels',n)
   if row:yield row
  except (TypeError,ValueError,OverflowError):continue
def wiki(o,g):
 for item in o['query']['pages']:
  try:
   info=item['imageinfo'][0];md=info['extmetadata'];require(md['LicenseShortName']['value']=='CC0' and CC.fullmatch(md['LicenseUrl']['value']) and info['size']<40000000,'not eligible')
   row=candidate(md['ObjectName']['value'],md['Artist']['value'],info['url'].split('?',1)[0],info['descriptionurl'],g,info['duration']);
   if row:yield row
  except (KeyError,IndexError,TypeError,ValueError,OverflowError):continue
def update(fetch=get):
 old,rows=read_all();inv=load(INV);done=set(inv['ids']);known={key(r) for r in rows};links={r[2] for r in rows};base=set(inv['baseKeys']);baseu=set(inv['baseUrls']);batch=[];ok=0;failures=0
 def add(items):
  for r in items:
   k=key(r)
   if k in known or r[2] in links or sha(pack(k)) in base or sha(r[2].encode()) in baseu:continue
   batch.append(r);known.add(k);links.add(r[2])
 try:
  items=fetch(ARCHIVE)['response']['docs'];require(len(items)>0,'empty archive');ok+=1
  pending=[o['identifier'] for o in items if ID.fullmatch(o['identifier']) and '..' not in o['identifier'] and CC.fullmatch(o['licenseurl']) and o['identifier'] not in done]
  for k in pending[:25]:
   try:
    if fetch==get:time.sleep(.65)
    add(album(k,fetch('https://archive.org/metadata/'+k)));done.add(k)
   except HTTPError as e:
    failures+=1
    if e.code in (403,429):break
   except Exception:failures+=1
 except Exception:failures+=1
 for j in range(3):
  g=STYLES[(inv['day']*3+j)%len(STYLES)];cur=inv['cursors'].get(g,'');url=COMMONS.replace('Electronic',quote(g))
  if cur:url+='&gcmcontinue='+quote(cur,safe='')+'&continue=gcmcontinue%7C%7C'
  try:
   if fetch==get:time.sleep(.6)
   reply=fetch(url);add(wiki(reply,g));inv['cursors'][g]=reply.get('continue',{}).get('gcmcontinue','');ok+=1
  except Exception:failures+=1
 require(ok,'all sources failed; retaining previous release');inv['ids']=sorted(done);inv['day']+=1
 if batch:
  if len(old['pages'])+((len(batch)+499)//500)>160:
   # Keep every old page immutable for clients still seeing a previous index.
   append({**old,'count':0,'pages':[]},rows+batch)
  else:append(old,batch)
 idx,now=read_all();require(now[:len(rows)]==rows,'old entries changed');store(INV,inv);print('new',len(batch),'revision',idx['revision'],'source errors',failures,'contacts',ok)
if __name__=='__main__':
 cmd=sys.argv[1]
 if cmd=='seed':seed(Path(sys.argv[2]))
 elif cmd=='update':update()
 elif cmd!='verify':raise SystemExit('publish.py seed DIR | update | verify')
 idx,rows=read_all();print('verified metadata rows',len(rows),'pages',len(idx['pages']),'revision',idx['revision'])
