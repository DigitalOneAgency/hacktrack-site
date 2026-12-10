import re,subprocess,json,os,shutil,datetime,sys,html as H
# usage: python3 tools/site.py <artifact index.html> <feed.xml> <output dir>
SRC,FEED,OUT=sys.argv[1],sys.argv[2],sys.argv[3]
src=open(SRC).read()
si=src.rindex('<script>')+8; sj=src.rindex('</script>')
js=src[si:sj]
stub='''var els={};function mk(){return{addEventListener(){},value:"",className:"",_t:null,_h:null,set textContent(v){this._t=String(v)},get textContent(){return this._t},set innerHTML(v){this._h=String(v)},get innerHTML(){return this._h}}}
var document={getElementById:function(i){return els[i]||(els[i]=mk())},querySelectorAll:function(){return[]}};
'''
def run(code,tail):
    open('/tmp/pre.js','w').write(stub+code+tail)
    return json.loads(subprocess.run(['node','/tmp/pre.js'],capture_output=True,text=True,check=True).stdout)
# pass 1: data
data=run(js,';console.log(JSON.stringify({rows:D.map(function(x){return{x:x,gl:gline(G[x[1]]),tk:tk(x),tips:tips(x),g:G[x[1]]||null,o:O[x[1]]||null,n:N[x[1]]||null,t:T[x[1]]||null}}),S:S}))')
def slug(s): return re.sub(r'[^a-z0-9]+','-',s.lower().replace("'","")).strip('-')
def short(name):
    b=name.split(' (')[0]
    return {"Woolworths Group":"Woolworths","Coles Group":"Coles","Monash IVF Group":"Monash IVF","OFX Group":"OFX","Flight Centre Travel Group":"Flight Centre","Bell Financial Group":"Bell Financial"}.get(b,b)
used={}
for r in data['rows']:
    x=r['x']; t=r['t']
    hasdata=bool((t and t['t']) or r['n'])
    kind='website-offline' if x[2]=='P' else ('data-breach' if (hasdata and x[2]=='C') else ('cyber-attack' if x[2]=='C' else 'cyber-incident'))
    s=slug(short(x[1]))+'-'+kind
    if s in used: s=s+'-'+x[0]
    used[s]=1; r['slug']=s; r['kind']=kind; r['short']=short(x[1])
P2={r['x'][1]:r['slug'] for r in data['rows']}
js2=js.replace('var L={C:"Confirmed"','var P2='+json.dumps(P2,ensure_ascii=False)+';\nvar L={C:"Confirmed"',1)
assert js2!=js
out=run(js2,';var o={};for(var k in els){o[k]={t:els[k]._t,h:els[k]._h,c:els[k].className}}console.log(JSON.stringify(o))')
h=src[:si]+js2+src[sj:]
def fill(i,content,cls=None):
    global h
    m=re.search(r'(<(\w+)[^>]*\bid="%s"[^>]*>)[^<]*(</\2>)'%re.escape(i),h)
    assert m,i
    tag=m.group(1)
    if cls: tag=tag.replace('class="latest"','class="%s"'%cls)
    h=h[:m.start()]+tag+content+m.group(3)+h[m.end():]
for i,v in out.items():
    if i in('q','strip'):continue
    if v['h'] is not None: fill(i,v['h'],v['c'] if i=='latest' else None)
    elif v['t'] is not None: fill(i,H.escape(v['t']))
BASE='https://hacktrack.com.au/'
tz=datetime.timezone(datetime.timedelta(hours=10)); now=datetime.datetime.now(tz).isoformat(timespec='seconds')
def headtags(title,desc,url,ld):
    d=H.escape(desc,quote=True); t=H.escape(title,quote=True)
    return '''<title>%s</title>
<meta name="description" content="%s">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<link rel="canonical" href="%s">
<meta property="og:type" content="website">
<meta property="og:site_name" content="HackTrack">
<meta property="og:title" content="%s">
<meta property="og:description" content="%s">
<meta property="og:url" content="%s">
<meta property="og:image" content="%sog.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="en_AU">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="%sog.png">
<meta name="theme-color" content="#000000">
<script type="application/ld+json">%s</script>'''%(t,d,url,t,d,url,BASE,BASE,json.dumps(ld,ensure_ascii=False))
desc="Which Australian companies have been hacked? HackTrack lists every reported data breach and cyber attack: what was taken, who's affected and what to do."
ld={"@context":"https://schema.org","@graph":[{"@type":"WebSite","@id":BASE+"#site","name":"HackTrack","url":BASE,"description":desc,"inLanguage":"en-AU"},{"@type":"WebPage","@id":BASE,"url":BASE,"name":"Australian Data Breaches & Hacks: Live List","isPartOf":{"@id":BASE+"#site"},"dateModified":now}]}
m=re.search(r'<title>HackTrack</title>\n<meta name="claude:search"[^>]*>',h); assert m
index=h[:m.start()]+headtags('Australian Data Breaches & Hacks: Live List | HackTrack',desc,BASE,ld)+h[m.end():]
index=index.replace('href="feed.xml"','href="/feed.xml"')
d=OUT
# remove previously generated incident folders (each holds only index.html), keep everything else
for name in os.listdir(d):
    p=os.path.join(d,name)
    if os.path.isdir(p) and not name.startswith('.') and name!='tools' and os.listdir(p)==['index.html']: shutil.rmtree(p)
open(d+'/index.html','w').write(index)
shutil.copy(FEED,d+'/feed.xml')
# company pages
basecss=re.search(r'<style>\n(.*?)</style>',src,re.S).group(1)
fonts=re.search(r'<link rel="preconnect".*?rel="stylesheet">',src,re.S).group(0)
icon=re.search(r'<link rel="icon"[^>]*>',src).group(0)
logo=re.search(r'<svg viewBox="0 0 24 24" aria-hidden="true">.*?</svg>',src,re.S).group(0)
PCSS='''
.top{background:var(--h-bg);color:var(--h-ink)}.top .wrap{display:flex;justify-content:space-between;align-items:center;padding-top:18px;padding-bottom:18px}
.logo{display:inline-flex;align-items:center;gap:9px;font-weight:600;font-size:19px;letter-spacing:-.035em;text-decoration:none}.logo svg{width:26px;height:26px}.logo span span{color:var(--h-muted);font-weight:500}
.top nav a{font-size:14px;font-weight:500;text-decoration:none;color:var(--h-bg);background:var(--h-ink);padding:8px 14px;border-radius:999px}
article{padding:34px 0 10px}
.eb{font:400 12px var(--mono);text-transform:uppercase;letter-spacing:.07em;color:var(--muted);margin:0 0 14px}
h1{font-size:clamp(34px,8.5vw,56px);line-height:1;font-weight:600;letter-spacing:-.045em;margin:0 0 16px;text-wrap:balance}
.st{display:inline-flex;align-items:center;gap:6px;font:500 13px/1 var(--body);padding:7px 11px 7px 10px;border-radius:999px;color:var(--c);background:color-mix(in srgb,var(--c) 10%,transparent)}.st::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--c)}
.lead{font-size:19px;line-height:1.45;margin:22px 0 10px;max-width:60ch}
.grp{color:var(--muted);margin:0 0 22px;max-width:60ch}
dl{margin:0;border-top:1px solid var(--ink);display:grid;grid-template-columns:110px 1fr}
dt,dd{padding:13px 0;border-bottom:1px solid var(--line);margin:0}
dt{font:400 11px/1.9 var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}
dd{overflow-wrap:anywhere}
.todo{margin:26px 0 0;padding:18px 20px;border-radius:16px;background:var(--soft)}.todo b{display:block;font-size:18px;font-weight:600;letter-spacing:-.02em;margin-bottom:10px}.todo ul{margin:0;padding-left:18px}.todo li{margin-bottom:8px}
.links{margin:26px 0 0;display:flex;flex-direction:column;gap:10px}.links p{margin:0}.links a{font-weight:600}
.src{font-size:13px;color:var(--muted);margin:22px 0 0}
.back{display:inline-block;margin:30px 0 0;text-decoration:none;font-weight:500;background:var(--ink);color:var(--bg);padding:12px 18px;border-radius:999px}
footer{display:flex;justify-content:space-between;padding:34px 0 50px;font:400 12px var(--mono);color:var(--muted)}
'''
L={'C':'Confirmed','I':'Under investigation','P':'Offline as a precaution'}
KW={'data-breach':'data breach','cyber-attack':'cyber attack','cyber-incident':'cyber incident','website-offline':'website offline'}
MON=['January','February','March','April','May','June','July','August','September','October','November','December']
urls=[BASE]
for r in data['rows']:
    x=r['x']; y,mo,dd=x[0].split('-'); when='%d %s %s'%(int(dd),MON[int(mo)-1],y)
    kw=KW[r['kind']]; h1='%s %s'%(r['short'],kw)
    title='%s %s (%s %s): what happened | HackTrack'%(r['short'],kw,MON[int(mo)-1][:3],y)
    pdesc=('%s %s: %s'%(r['short'],kw,x[4]))[:155]
    url=BASE+r['slug']+'/'
    s=data['S'][x[9]]
    rows=''
    if x[2]!='P': rows+='<dt>By whom</dt><dd>%s</dd>'%H.escape(x[5] or 'Not identified')
    rows+='<dt>Affected</dt><dd>%s</dd>'%H.escape(x[7] or 'Not disclosed')
    rows+=r['tk']
    g=r['g']
    if g and g['p']: rows+='<dt>Owned by</dt><dd>%s</dd>'%H.escape(g['p'])
    if g and g['ok']: rows+='<dt>Not hit</dt><dd>%s. Same owner, but no hack reported.</dd>'%H.escape(', '.join(g['ok']))
    if x[6]: rows+='<dt>Site tech</dt><dd>%s</dd>'%H.escape(x[6])
    rows+='<dt>Reported</dt><dd>%s</dd>'%when
    links=''
    if r['o']: links+='<p>Official updates: <a href="%s">%s</a></p>'%(r['o'][1],H.escape(r['o'][0]))
    if x[2]!='P':
        links+='<p>Worried your details were taken? <a href="https://haveibeenpwned.com/">Check your email on Have I Been Pwned</a></p>'
        links+='<p>Not sure what to do? <a href="/#help">Five steps if your details were taken</a></p>'
    tips=r['tips'].replace('<b>If this is you</b>','<b>If this is you</b>')
    pld={"@context":"https://schema.org","@type":"WebPage","url":url,"name":h1,"description":pdesc,"dateModified":now,"isPartOf":{"@id":BASE+"#site"}}
    page='''<!DOCTYPE html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
%s
%s
%s
<style>
%s%s</style>
</head>
<body>
<div class="top"><div class="wrap"><a class="logo" href="/" aria-label="HackTrack home">%s<span>Hack<span>Track</span></span></a><nav><a href="/">All incidents</a></nav></div></div>
<div class="wrap"><article>
<p class="eb">%s · %s%s</p>
<h1>%s</h1>
<span class="st %s">%s</span>
<p class="lead">%s</p>
%s
<dl>%s</dl>
%s
<div class="links">%s</div>
<p class="src">Source: <a href="%s">%s</a>, citing %s. HackTrack lists only what has been published. Last checked %s.</p>
<a class="back" href="/">See every Australian hack</a>
</article>
<footer><span>HackTrack</span><a href="https://cisoadvisory.com.au/">CISO Advisory</a></footer>
</div>
</body>
</html>
'''%(headtags(title,pdesc,url,pld),icon,fonts,basecss,PCSS,logo,when,H.escape(x[3]),' · via a supplier' if x[8] else '',H.escape(h1),x[2],L[x[2]],H.escape(x[4]),('<p class="grp">%s</p>'%H.escape(r['gl'])) if r['gl'] else '',rows,tips,links,s[1],H.escape(s[0]),H.escape(x[10]),now[:10])
    os.makedirs(d+'/'+r['slug'])
    open(d+'/'+r['slug']+'/index.html','w').write(page)
    urls.append(url)
open(d+'/robots.txt','w').write('User-agent: *\nAllow: /\n\nSitemap: %ssitemap.xml\n'%BASE)
open(d+'/sitemap.xml','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>%s</loc><lastmod>%s</lastmod></url>\n'%(u,now[:10]) for u in urls)+'</urlset>\n')
print(len(urls),'urls; index',len(index))
