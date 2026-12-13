# -*- coding: utf-8 -*-
# 生成静态 demo 站:首页 + 型号页 + 品牌页 + 对照查询器 + sitemap
# 用法: python build.py  → 输出到 ./site/
import os, json, re, html, shutil
from data import BRANDS, FAMILIES, our_model

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'site')
SITE_NAME = "Kilowatt Lamps (Archive Demo)"
WA = "8613049301888"
OFFICIAL = "https://kilowattlamps.com"
BASE = ""                                # 相对路径,GitHub Pages 子路径也能跑

def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

# ---------- 展开:每个品牌型号一页 ----------
LAMPS = []   # dict: slug, brand, brand_name, model, watt, fam, fam_type, app, equivalents[], fits[], ours
for fam_slug, watt, ftype, app, models, fits in FAMILIES:
    ours = our_model(fam_slug, watt)
    for b, m in models.items():
        eq = [(BRANDS[bb], mm, f"{slugify(bb+'-'+mm)}.html") for bb, mm in models.items() if bb != b]
        LAMPS.append(dict(
            slug=slugify(b+'-'+m), brand=b, brand_name=BRANDS[b], model=m, watt=watt,
            fam=fam_slug, fam_type=ftype, app=app, equivalents=eq, fits=fits, ours=ours))

by_brand = {}
for L in LAMPS: by_brand.setdefault(L['brand'], []).append(L)

# ---------- 公共壳 ----------
CSS = """
:root{--navy:#12283F;--gold:#E8C86A;--ink:#1a1a1a;--muted:#6b7280;--line:#e5e7eb;--bg:#f7f8fa}
*{box-sizing:border-box}body{margin:0;font-family:Inter,Segoe UI,Arial,sans-serif;color:var(--ink);background:#fff;line-height:1.55}
a{color:var(--navy)}
.top{background:var(--navy);color:#fff;padding:14px 0}
.top .in{display:flex;align-items:center;justify-content:space-between;gap:16px}
.brand{font-weight:800;letter-spacing:.5px;color:#fff;text-decoration:none;font-size:18px}
.brand span{color:var(--gold)}
.nav a{color:#dbe3ee;text-decoration:none;margin-left:18px;font-size:14px}
.in{max-width:1080px;margin:0 auto;padding:0 20px}
.hero{background:linear-gradient(180deg,#f7f8fa,#fff);padding:44px 0 28px}
h1{font-size:30px;margin:0 0 8px}h2{font-size:20px;margin:26px 0 10px;color:var(--navy)}
.sub{color:var(--muted);font-size:15px}
.search{display:flex;gap:8px;margin:18px 0 6px;max-width:640px}
.search input{flex:1;padding:12px 14px;border:1px solid #cbd2dc;border-radius:8px;font-size:15px}
.search button,.btn{background:var(--navy);color:#fff;border:0;border-radius:8px;padding:12px 18px;font-weight:600;cursor:pointer;text-decoration:none;display:inline-block}
.btn.wa{background:#25D366}
#res{max-width:640px;border:1px solid var(--line);border-radius:8px;display:none;margin-top:6px;background:#fff}
#res a{display:block;padding:10px 14px;border-bottom:1px solid var(--line);text-decoration:none}
#res a:last-child{border:0}#res a:hover{background:var(--bg)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px;margin:12px 0}
.card{border:1px solid var(--line);border-radius:10px;padding:14px;background:#fff}
.card a{text-decoration:none;font-weight:600}
.card .m{color:var(--muted);font-size:13px;margin-top:4px}
table{border-collapse:collapse;width:100%;margin:8px 0 16px;font-size:14px}
th,td{border:1px solid var(--line);padding:9px 10px;text-align:left;vertical-align:top}
th{background:var(--bg);color:var(--navy)}
.spec{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px;margin:10px 0}
.spec div{background:var(--bg);border-radius:8px;padding:10px 12px}
.spec b{display:block;color:var(--muted);font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.4px}
.cta{background:var(--navy);color:#fff;border-radius:12px;padding:22px;margin:26px 0;display:flex;gap:16px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.cta h3{margin:0 0 4px;font-size:18px}.cta p{margin:0;color:#c9d4e2;font-size:14px}
.chips a{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:5px 12px;margin:4px 6px 0 0;font-size:13px;text-decoration:none}
.note{font-size:12px;color:var(--muted);margin-top:22px}
footer{border-top:1px solid var(--line);padding:22px 0;color:var(--muted);font-size:13px;margin-top:40px}
.crumb{font-size:13px;color:var(--muted);margin-bottom:10px}.crumb a{text-decoration:none}
.faq details{border:1px solid var(--line);border-radius:8px;padding:10px 14px;margin:8px 0}
.faq summary{cursor:pointer;font-weight:600}
@media(max-width:600px){h1{font-size:23px}.nav a{margin-left:10px}}
"""

SEARCH_JS = """
<script>
let DATA=null;
async function load(){ if(!DATA){ const r=await fetch('%(base)sdata.json'); DATA=await r.json(); } return DATA; }
function norm(s){return (s||'').toLowerCase().replace(/[^a-z0-9]/g,'');}
async function go(q){
  const box=document.getElementById('res'); const d=await load(); const n=norm(q);
  if(!n){box.style.display='none';return;}
  const hits=d.filter(x=>norm(x.model).includes(n)||norm(x.brand_name+x.model).includes(n)||norm(x.ours).includes(n)).slice(0,12);
  box.innerHTML=hits.length?hits.map(x=>`<a href="%(base)slamps/${x.slug}.html"><b>${x.brand_name} ${x.model}</b> <span style="color:#6b7280">— ${x.watt}W · equivalents: ${x.eqn} · our model ${x.ours}</span></a>`).join(''):'<a>No match — send us the model on WhatsApp, we will cross-reference it.</a>';
  box.style.display='block';
}
document.addEventListener('DOMContentLoaded',()=>{const i=document.getElementById('q'); if(i){i.addEventListener('input',e=>go(e.target.value));}});
</script>
"""

def shell(title, body, desc, base="", canonical="", extra_head=""):
    target_url = OFFICIAL + (canonical if canonical else "/")
    banner = (
        f'<div style="background:#fff7ed;border-bottom:2px solid #f59e0b;padding:12px 16px;text-align:center;font-size:14px;color:#7c2d12">'
        f'<b>Moved:</b> This early demo has been superseded by our official technical catalog &amp; RFQ portal at '
        f'<a href="{target_url}" style="font-weight:700;color:#9a3412;text-decoration:underline">{target_url}</a> '
        f'(Email: <a href="mailto:sales@kilowattlamps.com" style="color:#9a3412">sales@kilowattlamps.com</a> · WhatsApp: +86 130 4930 1888).'
        f'</div>'
    )
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,follow">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
{extra_head}
<style>{CSS}</style></head><body>
{banner}
<div class="top"><div class="in"><a class="brand" href="{OFFICIAL}/">KILOWATT <span>LAMPS</span></a>
<div class="nav"><a href="{OFFICIAL}/">Official Site</a><a href="{OFFICIAL}/cross-reference">Cross Reference</a><a href="{OFFICIAL}/quote">Request Quote</a><a href="https://wa.me/{WA}">WhatsApp</a></div></div></div>
{body}
<footer><div class="in">© Kilowatt Lamps · Archive demo only. Visit our official catalog at <a href="{OFFICIAL}/">kilowattlamps.com</a>. All OEM brand names and part numbers belong to their respective owners and are shown for identification only.</div></footer>
{SEARCH_JS % {'base': base}}
</body></html>"""

def wa_link(text):
    from urllib.parse import quote
    return f"https://wa.me/{WA}?text={quote(text)}"

# ---------- 型号页 ----------
def lamp_page(L):
    base = "../"
    t = f"{L['brand_name']} {L['model']} Replacement & Equivalent Xenon Lamp ({L['watt']}W)"
    desc = f"Compatible replacement for {L['brand_name']} {L['model']} {L['watt']}W xenon short-arc lamp. Cross reference to {', '.join(e[0]+' '+e[1] for e in L['equivalents'][:4])} and more. Our model {L['ours']}."
    eq_rows = "".join(f"<tr><td>{html.escape(b)}</td><td><a href='{u}'>{html.escape(m)}</a></td></tr>" for b,m,u in L['equivalents'])
    fits = "".join(f"<li>{html.escape(f)}</li>" for f in L['fits'])
    faq = [
        (f"Is {L['ours']} a direct replacement for {L['brand_name']} {L['model']}?",
         f"Yes. {L['ours']} is built to the same wattage ({L['watt']}W), lamp type ({L['fam_type']}) and base/connection as the {L['brand_name']} {L['model']}, so it fits the same lamphouse without modification."),
        (f"What other lamps are equivalent to {L['brand_name']} {L['model']}?",
         "Equivalent models from other manufacturers: " + "; ".join(f"{b} {m}" for b,m,_ in L['equivalents']) + "."),
        ("Do you ship internationally and what is the lead time?",
         "Yes. In-stock lamps ship within 2–3 business days by DHL/FedEx with reinforced packaging. Send us your model number on WhatsApp for a same-day quote."),
    ]
    faq_html = "".join(f"<details><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>" for q,a in faq)
    ld = {
        "@context":"https://schema.org","@graph":[
        {"@type":"Product","name":f"{L['ours']} — compatible with {L['brand_name']} {L['model']}",
         "brand":{"@type":"Brand","name":SITE_NAME},"sku":L['ours'],
         "description":desc,
         "additionalProperty":[
            {"@type":"PropertyValue","name":"Wattage","value":f"{L['watt']} W"},
            {"@type":"PropertyValue","name":"Lamp type","value":L['fam_type']},
            {"@type":"PropertyValue","name":"Replaces","value":f"{L['brand_name']} {L['model']}"},
            {"@type":"PropertyValue","name":"Equivalent to","value":", ".join(f"{b} {m}" for b,m,_ in L['equivalents'])}],
         "offers":{"@type":"Offer","availability":"https://schema.org/InStock","priceCurrency":"USD","price":"0","description":"Quote on request"}},
        {"@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in faq]},
        {"@type":"BreadcrumbList","itemListElement":[
            {"@type":"ListItem","position":1,"name":"Home","item":"index.html"},
            {"@type":"ListItem","position":2,"name":L['brand_name'],"item":f"brands/{L['brand']}.html"},
            {"@type":"ListItem","position":3,"name":L['model']}]}]}
    body = f"""
<div class="in" style="padding-top:22px">
<div class="crumb"><a href="{base}index.html">Home</a> › <a href="{base}brands/{L['brand']}.html">{html.escape(L['brand_name'])}</a> › {html.escape(L['model'])}</div>
<h1>{html.escape(L['brand_name'])} {html.escape(L['model'])} — Replacement &amp; Equivalent</h1>
<p class="sub">{L['watt']}W {html.escape(L['fam_type'])} · {html.escape(L['app'])}</p>

<div class="spec">
<div><b>Wattage</b>{L['watt']} W</div>
<div><b>Lamp type</b>{html.escape(L['fam_type'])}</div>
<div><b>Application</b>{html.escape(L['app'])}</div>
<div><b>Our compatible model</b>{L['ours']}</div>
<div><b>Original brand</b>{html.escape(L['brand_name'])}</div>
<div><b>Lead time</b>2–3 days in stock · DHL/FedEx</div>
</div>

<div class="cta"><div><h3>Need a {html.escape(L['model'])} replacement?</h3><p>Verified wattage, base and lamphouse fit — visit our official portal at kilowattlamps.com for a 24-hour written quote.</p></div>
<a class="btn wa" href="{OFFICIAL}/quote?model={L['brand_name']}+{L['model']}">Request quote on kilowattlamps.com</a></div>

<h2>Cross reference — lamps equivalent to {html.escape(L['brand_name'])} {html.escape(L['model'])}</h2>
<table><tr><th style="width:36%">Manufacturer</th><th>Equivalent model</th></tr>{eq_rows}
<tr><td><b>{SITE_NAME}</b></td><td><b>{L['ours']}</b> (compatible replacement)</td></tr></table>

<h2>Fits / used in</h2><ul>{fits}</ul>

<h2>Frequently asked</h2><div class="faq">{faq_html}</div>

<h2>Other {L['watt']}W lamps</h2><div class="chips">{"".join(f"<a href='{base}lamps/{X['slug']}.html'>{html.escape(X['brand_name'])} {html.escape(X['model'])}</a>" for X in LAMPS if X['watt']==L['watt'] and X['slug']!=L['slug'])}</div>

<p class="note">Cross-reference data compiled from published manufacturer and distributor charts. {SITE_NAME} lamps are compatible replacements and are not manufactured by or affiliated with {html.escape(L['brand_name'])}. Verify lamphouse compatibility before ordering.</p>
</div>"""
    head = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
    return shell(t, body, desc, base=base, canonical=f"/lamps/{L['slug']}", extra_head=head)

# ---------- 品牌页 ----------
def brand_page(b):
    base = "../"
    items = sorted(by_brand[b], key=lambda x: x['watt'])
    cards = "".join(f"<div class='card'><a href='{base}lamps/{L['slug']}.html'>{html.escape(L['model'])}</a><div class='m'>{L['watt']}W · {html.escape(L['fam_type'])}</div></div>" for L in items)
    t = f"{BRANDS[b]} xenon lamp replacements & cross reference"
    body = f"""<div class="in" style="padding-top:22px"><div class="crumb"><a href="{base}index.html">Home</a> › {html.escape(BRANDS[b])}</div>
<h1>{html.escape(BRANDS[b])} xenon lamps — compatible replacements</h1><p class="sub">{len(items)} models cross-referenced. Click any model for equivalents and a quote.</p>
<div class="grid">{cards}</div></div>"""
    return shell(t, body, f"Compatible replacements and cross reference for {len(items)} {BRANDS[b]} xenon short-arc lamp models.", base=base, canonical=f"/brands/{b}")

# ---------- 首页 / 品牌索引 / 对照总表 ----------
def index_page():
    fam_cards = "".join(f"<div class='card'><a href='cross-reference.html#{fs}'>{w}W · {html.escape(ft)}</a><div class='m'>{len(ms)} brands · our {our_model(fs,w)}</div></div>" for fs,w,ft,app,ms,fits in FAMILIES)
    brand_cards = "".join(f"<div class='card'><a href='brands/{b}.html'>{html.escape(BRANDS[b])}</a><div class='m'>{len(by_brand[b])} models</div></div>" for b in by_brand)
    body = f"""<div class="hero"><div class="in">
<h1>Xenon short-arc lamp cross reference &amp; replacements</h1>
<p class="sub">Archive demo. Please use our updated official catalog at <a href="{OFFICIAL}/">kilowattlamps.com</a> covering 1–30 kW xenon, mercury lithography and UV exposure lamps.</p>
<div class="search"><input id="q" placeholder="e.g. XBO 2000W/HS, UXL-30SC, CDXL-30, XM4500HS" autocomplete="off"><button onclick="go(document.getElementById('q').value)">Find equivalents</button></div>
<div id="res"></div>
<p class="sub" style="font-size:13px">{len(LAMPS)} models · {len(FAMILIES)} lamp families · 500W – 10,000W · cinema, digital cinema, follow spots, searchlights, solar simulators</p>
</div></div>
<div class="in">
<h2>Browse by brand</h2><div class="grid">{brand_cards}</div>
<h2>Browse by wattage / type</h2><div class="grid">{fam_cards}</div>
<div class="cta"><div><h3>Can't find your model?</h3><p>Send a photo of the lamp label — we cross-reference it and quote within the same day.</p></div><a class="btn wa" href="{wa_link('Hi, please help me cross-reference this xenon lamp:')}">WhatsApp us</a></div>
</div>"""
    return shell("Xenon Lamp Cross Reference & Compatible Replacements | " + SITE_NAME, body,
                 "Cross-reference tool for xenon short-arc lamps: OSRAM XBO, USHIO UXL/DXL, Christie CXL/CDXL, ORC, Hanovia, Philips. Compatible replacements 500W–10kW for cinema, searchlights and solar simulators.")

def brands_index():
    cards = "".join(f"<div class='card'><a href='brands/{b}.html'>{html.escape(BRANDS[b])}</a><div class='m'>{len(by_brand[b])} models</div></div>" for b in by_brand)
    return shell("Brands — xenon lamp cross reference", f"<div class='in' style='padding-top:22px'><h1>Brands</h1><div class='grid'>{cards}</div></div>", "All xenon lamp brands with compatible replacements.", canonical="/brands")

def xref_page():
    rows = ""
    for fs,w,ft,app,ms,fits in FAMILIES:
        cells = "".join(f"<td><a href='lamps/{slugify(b+'-'+m)}.html'>{html.escape(m)}</a></td>" if b in ms else "<td>—</td>" for b in BRANDS if b in ('osram','ushio','christie','orc','hanovia','philips','yumex','sqp','lti'))
        rows += f"<tr id='{fs}'><td><b>{w}W</b><br><span style='color:#6b7280;font-size:12px'>{html.escape(ft)}</span></td>{cells}<td><b>{our_model(fs,w)}</b></td></tr>"
    heads = "".join(f"<th>{html.escape(BRANDS[b])}</th>" for b in ('osram','ushio','christie','orc','hanovia','philips','yumex','sqp','lti'))
    body = f"""<div class="in" style="padding-top:22px"><h1>Xenon lamp cross reference chart</h1>
<p class="sub">Every row is one interchangeable family. Click a model for details and a quote.</p>
<div class="search"><input id="q" placeholder="Search a model…" autocomplete="off"><button onclick="go(document.getElementById('q').value)">Search</button></div><div id="res"></div>
<div style="overflow-x:auto"><table><tr><th>Wattage / type</th>{heads}<th>{SITE_NAME}</th></tr>{rows}</table></div>
<p class="note">Sources: Superior Quartz short-arc cross reference; Techni-Lux Xenon Cross Reference Guide; manufacturer data. Demo — verify before ordering.</p></div>"""
    return shell("Xenon Lamp Cross Reference Chart — OSRAM, USHIO, Christie, ORC, Hanovia, Philips", body, "Interchange chart for xenon short-arc lamps across all major brands, 500W–10kW.", canonical="/cross-reference")

# ---------- 写文件 ----------
# 只清生成物,保留 site/.git(gh-pages 分支仓库),否则 Windows 下只读对象文件会让 rmtree 报错
if os.path.exists(OUT):
    for name in os.listdir(OUT):
        if name == '.git': continue
        p = os.path.join(OUT, name)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
os.makedirs(os.path.join(OUT,'lamps'), exist_ok=True); os.makedirs(os.path.join(OUT,'brands'), exist_ok=True)
def w(p, s):
    with open(os.path.join(OUT,p),'w',encoding='utf-8') as f: f.write(s)

w('index.html', index_page()); w('brands.html', brands_index()); w('cross-reference.html', xref_page())
for b in by_brand: w(f'brands/{b}.html', brand_page(b))
for L in LAMPS: w(f'lamps/{L["slug"]}.html', lamp_page(L))
w('data.json', json.dumps([dict(slug=L['slug'],brand_name=L['brand_name'],model=L['model'],watt=L['watt'],ours=L['ours'],eqn=len(L['equivalents'])) for L in LAMPS], ensure_ascii=False))
urls = ['index.html','brands.html','cross-reference.html']+[f'brands/{b}.html' for b in by_brand]+[f'lamps/{L["slug"]}.html' for L in LAMPS]
w('robots.txt', 'User-agent: *\nAllow: /\n')
w('.nojekyll','')
print('型号页:',len(LAMPS),'| 家族:',len(FAMILIES),'| 品牌:',len(by_brand),'| 总页数:',len(urls))
