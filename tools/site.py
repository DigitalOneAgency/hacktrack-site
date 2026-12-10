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
data=run(js,';console.log(JSON.stringify({rows:D.map(function(x){return{x:x,gl:gline(G[x[1]]),tk:tk(x),tips:tips(x),g:G[x[1]]||null,o:O[x[1]]||null,u:U[x[1]]||null,n:N[x[1]]||null,t:T[x[1]]||null}}),S:S}))')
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
def headtags(title,desc,url,ld,img='og.png'):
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
<meta property="og:image" content="%s%s">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="en_AU">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="%s%s">
<meta name="theme-color" content="#000000">
<script type="application/ld+json">%s</script>'''%(t,d,url,t,d,url,BASE,img,BASE,img,json.dumps(ld,ensure_ascii=False))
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
.log{margin:26px 0 0}.log b{display:block;font:500 11px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-bottom:10px}.log ol{list-style:none;margin:0;padding:0 0 0 16px;border-left:1px solid var(--line)}.log li{position:relative;padding:0 0 12px}.log li:last-child{padding-bottom:0}.log li::before{content:'';position:absolute;left:-20px;top:9px;width:7px;height:7px;border-radius:50%;background:var(--ink)}.log li span{display:block;font:400 11px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}
.share{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:26px 0 0}.share b{font:500 11px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-right:4px}.share a,.share button{font:500 14px var(--body);color:var(--ink);background:var(--bg);border:1px solid var(--line);border-radius:999px;padding:8px 14px;text-decoration:none;cursor:pointer}
.prose h2{font-size:22px;font-weight:600;letter-spacing:-.02em;margin:30px 0 8px}.prose p,.prose li{max-width:64ch;color:var(--muted)}.prose b{color:var(--ink);font-weight:600}.prose ul{padding-left:20px}
.top nav{display:flex;align-items:center;gap:8px}.tm{display:inline-flex;align-items:center;justify-content:center;width:36px;height:36px;border-radius:999px;border:1px solid rgba(255,255,255,.22);background:transparent;color:#fff;cursor:pointer;flex:none}
.back{display:inline-block;margin:30px 0 0;text-decoration:none;font-weight:500;background:var(--ink);color:var(--bg);padding:12px 18px;border-radius:999px}
footer{display:flex;justify-content:space-between;padding:34px 0 50px;font:400 12px var(--mono);color:var(--muted)}
'''
L={'C':'Confirmed','I':'Under investigation','P':'Offline as a precaution'}
KW={'data-breach':'data breach','cyber-attack':'cyber attack','cyber-incident':'cyber incident','website-offline':'website offline'}
MON=['January','February','March','April','May','June','July','August','September','October','November','December']
urls=[BASE]
HERE=os.path.dirname(os.path.abspath(__file__))
try:
    from PIL import Image,ImageDraw,ImageFont
    F6=lambda z:ImageFont.truetype(HERE+'/fonts/geist-600.ttf',z); F4=lambda z:ImageFont.truetype(HERE+'/fonts/geist-400.ttf',z); FM=lambda z:ImageFont.truetype(HERE+'/fonts/geistmono-400.ttf',z)
    BASEIMG=Image.open(d+'/og.png').convert('RGB')
except Exception:
    Image=None
SC={'C':('#ff5a4d','CONFIRMED'),'I':('#f2b23e','UNDER INVESTIGATION'),'P':('#9a9a9a','OFFLINE AS A PRECAUTION')}
def card(r,when,kw):
    if not Image: return None
    try:
        W,Hh=1200,630; im=Image.new('RGB',(W,Hh),'#000'); im.paste(BASEIMG.crop((0,0,W,190)),(0,0)); dr=ImageDraw.Draw(im)
        col,lab=SC[r['x'][2]]
        dr.ellipse([82,232,98,248],fill=col); dr.text((112,226),lab+'  ·  '+when.upper(),font=FM(24),fill='#9a9a9a')
        words=(r['short']+' '+kw).split(); lines=[]; cur=''
        size=104
        while True:
            lines=[];cur=''
            for w in words:
                t=(cur+' '+w).strip()
                if dr.textlength(t,font=F6(size))>1040 and cur: lines.append(cur); cur=w
                else: cur=t
            lines.append(cur)
            if len(lines)<=2 or size<=60: break
            size-=8
        y=280
        for ln in lines[:3]:
            dr.text((80,y),ln,font=F6(size),fill='#fff'); y+=int(size*1.08)
        sub=('{:,} records (company figure)'.format(r['n']) if r['n'] else (r['x'][7] if r['x'][7] and len(r['x'][7])<60 else ''))
        if sub: dr.text((82,min(y+14,520)),sub,font=F4(34),fill='#9a9a9a')
        dr.text((82,565),'HACKTRACK.COM.AU',font=FM(22),fill='#9a9a9a')
        os.makedirs(d+'/og',exist_ok=True); im.save(d+'/og/'+r['slug']+'.png')
        return 'og/'+r['slug']+'.png'
    except Exception:
        return None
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
    ogimg=card(r,when,kw) or ('og/'+r['slug']+'.png' if os.path.exists(d+'/og/'+r['slug']+'.png') else 'og.png')
    ulog=('<div class="log"><b>Updates</b><ol>'+''.join('<li><span>%s</span>%s</li>'%(H.escape(a),H.escape(b)) for a,b in r['u'])+'</ol></div>') if r.get('u') else ''
    import urllib.parse as UP
    stext=UP.quote('%s: what happened, what was taken and what to do'%h1); surl=UP.quote(url,safe='')
    share='<div class="share"><b>Share</b><a href="https://wa.me/?text=%s%%20%s">WhatsApp</a><a href="https://www.facebook.com/sharer/sharer.php?u=%s">Facebook</a><a href="https://twitter.com/intent/tweet?text=%s&amp;url=%s">X</a><a href="mailto:?subject=%s&amp;body=%s">Email</a><button type="button" id="cp">Copy link</button></div>'%(stext,surl,surl,stext,surl,stext,surl)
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
<script>try{var t=localStorage.getItem("ht-theme");if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t)}catch(_){}</script>
</head>
<body>
<div class="top"><div class="wrap"><a class="logo" href="/" aria-label="HackTrack home">%s<span>Hack<span>Track</span></span></a><nav><a href="/">All incidents</a><button type="button" class="tm" id="tm" aria-label="Switch between light and dark"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/></svg></button></nav></div></div>
<div class="wrap"><article>
<p class="eb">%s · %s%s</p>
<h1>%s</h1>
<span class="st %s">%s</span>
<p class="lead">%s</p>
%s
<dl>%s</dl>
%s
%s
<div class="links">%s</div>
%s
<p class="src">Source: <a href="%s">%s</a>, citing %s. HackTrack lists only what has been published. Last checked %s.</p>
<a class="back" href="/">See every Australian hack</a>
</article>
<script>var c=document.getElementById("cp");if(c)c.addEventListener("click",function(){try{navigator.clipboard.writeText(location.href).then(function(){c.textContent="Copied"})}catch(_){c.textContent=location.href}});</script>
<footer><span>HackTrack</span><span><a href="/how-we-verify/">How we verify</a> · <a href="https://cisoadvisory.com.au/">CISO Advisory</a></span></footer>
</div>
<script>(function(){var b=document.getElementById("tm");if(!b)return;b.addEventListener("click",function(){var r=document.documentElement,c=r.getAttribute("data-theme")||(matchMedia("(prefers-color-scheme:dark)").matches?"dark":"light"),n=c==="dark"?"light":"dark";r.setAttribute("data-theme",n);try{localStorage.setItem("ht-theme",n)}catch(_){}})})();</script>
</body>
</html>
'''%(headtags(title,pdesc,url,pld,ogimg),icon,fonts,basecss,PCSS,logo,when,H.escape(x[3]),' · via a supplier' if x[8] else '',H.escape(h1),x[2],L[x[2]],H.escape(x[4]),('<p class="grp">%s</p>'%H.escape(r['gl'])) if r['gl'] else '',rows,ulog,tips,links,share,s[1],H.escape(s[0]),H.escape(x[10]),now[:10])
    os.makedirs(d+'/'+r['slug'])
    open(d+'/'+r['slug']+'/index.html','w').write(page)
    urls.append(url)
hv_title='How HackTrack verifies incidents | HackTrack'; hv_desc='How HackTrack decides what to list: only incidents the organisation itself has acknowledged, checked against published sources every hour.'
hv_url=BASE+'how-we-verify/'
hv='''<!DOCTYPE html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
%s
%s
%s
<style>
%s%s</style>
<script>try{var t=localStorage.getItem("ht-theme");if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t)}catch(_){}</script>
</head>
<body>
<div class="top"><div class="wrap"><a class="logo" href="/" aria-label="HackTrack home">%s<span>Hack<span>Track</span></span></a><nav><a href="/">All incidents</a><button type="button" class="tm" id="tm" aria-label="Switch between light and dark"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/></svg></button></nav></div></div>
<div class="wrap"><article class="prose">
<p class="eb">About</p>
<h1>How we verify</h1>
<p class="lead">HackTrack lists cyber incidents affecting Australians. It only reports what has been published, and it says so when something isn't known.</p>
<h2>What gets listed</h2>
<ul>
<li><b>Confirmed.</b> The organisation itself has said it happened, usually in a customer notice, a media statement or an ASX announcement.</li>
<li><b>Investigating.</b> The organisation has acknowledged an incident but not yet what it involved.</li>
<li><b>Precaution.</b> The organisation took a website or system offline itself and has reported no breach. These are not counted as hacks.</li>
</ul>
<h2>What doesn't</h2>
<p>An organisation that has only been named by a criminal group or on a leak site is not listed. Criminals lie, and a false listing can hurt a business that did nothing wrong. Where a group claims an incident the organisation has already acknowledged, the claim is shown and labelled as a claim.</p>
<h2>Where the details come from</h2>
<p>Every entry names its source and the outlets that source cites. Where we have it, the entry links to the organisation's own notice. Figures for records exposed are the organisation's own. A seller's or hacker's number is never used in a total.</p>
<h2>What we don't guess</h2>
<p>If an organisation hasn't said how the attackers got in, who they were, how many people are affected or what was taken, the entry says "not disclosed". HackTrack never links an incident to a software flaw unless the organisation or a government agency has.</p>
<h2>Sister brands</h2>
<p>When one brand in a group is hit, the entry names the owner and lists the sister brands that have not reported an incident, so nobody assumes the worst about a company that wasn't involved.</p>
<h2>How often it's checked</h2>
<p>The sources are re-checked every hour. An incident appears after it has been reported, not when it happens, so there is always a delay.</p>
<h2>Outside services</h2>
<p>Links to Have I Been Pwned, IDCARE, Scamwatch and ReportCyber go to independent services that HackTrack does not run.</p>
<a class="back" href="/">See every Australian hack</a>
</article>
<footer><span>HackTrack</span><a href="https://cisoadvisory.com.au/">CISO Advisory</a></footer>
</div>
<script>(function(){var b=document.getElementById("tm");if(!b)return;b.addEventListener("click",function(){var r=document.documentElement,c=r.getAttribute("data-theme")||(matchMedia("(prefers-color-scheme:dark)").matches?"dark":"light"),n=c==="dark"?"light":"dark";r.setAttribute("data-theme",n);try{localStorage.setItem("ht-theme",n)}catch(_){}})})();</script>
</body>
</html>
'''%(headtags(hv_title,hv_desc,hv_url,{"@context":"https://schema.org","@type":"AboutPage","url":hv_url,"name":"How HackTrack verifies incidents","isPartOf":{"@id":BASE+"#site"}}),icon,fonts,basecss,PCSS,logo)
os.makedirs(d+'/how-we-verify',exist_ok=True); open(d+'/how-we-verify/index.html','w').write(hv); urls.append(hv_url)
open(d+'/robots.txt','w').write('User-agent: *\nAllow: /\n\nSitemap: %ssitemap.xml\n'%BASE)
open(d+'/sitemap.xml','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>%s</loc><lastmod>%s</lastmod></url>\n'%(u,now[:10]) for u in urls)+'</urlset>\n')
print(len(urls),'urls; index',len(index))
