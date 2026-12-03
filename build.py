#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bhubaneswar HomeFix - Deploy-Once, Edge-Inject Forever static generator.
Zero dependencies (Python 3 standard library only).

Usage (Termux):   python build.py
Optional:         EMPIRE_WHATSAPP=919876543210 python build.py
Deploy the ./dist folder to Netlify ONCE. Later changes go through the
Netlify Snippet Injection <script> (netlify_snippet.html), never a rebuild.
"""
import csv
import json
import os
import html
import re
import hashlib
import random
import urllib.request
import datetime
import threading

# ----------------------------------------------------------------------------
# LOCKED CONFIG
# ----------------------------------------------------------------------------
DOMAIN = "https://bbsr-homefix.netlify.app"
SITE_NAME = "Bhubaneswar HomeFix \u2013 Verified AC, RO & Appliance Repair Index"
NICHE = "Home Appliance, AC, RO, Fridge, Washing Machine & Electrical Repair"
CITY = "Bhubaneswar"
STATE = "Odisha"
GEO_LAT, GEO_LON = 20.2961, 85.8245
# >>> SET YOUR PERSONAL WHATSAPP (country code + number, digits only) <<<
EMPIRE_WHATSAPP = os.environ.get("EMPIRE_WHATSAPP", "910000000000")
DIST = "dist"
CHUNK = 4000
INDEXNOW_KEY = "7eb957f3545445daae0adcbab99f28df"
COUPON_CODE = "VIP150BBSR"
COUPON_OFF = 150
SISTERS = [
    ("Bhubaneswar Dental Care", "https://bbsr-dentalcare.netlify.app/"),
    ("Bhubaneswar PG Finder", "https://bbsr-pgfinder.netlify.app/"),
    ("Bhubaneswar Packers & Movers", "https://bbsr-packers.netlify.app/"),
    ("Bhubaneswar Interiors", "https://bbsr-interiors.netlify.app/"),
]

TODAY = datetime.date.today()
TODAY_ISO = TODAY.isoformat()
TODAY_HUMAN = TODAY.strftime("%d %b %Y")


# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------
def e(s):
    return html.escape(str(s), quote=True)


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def digits(s):
    return re.sub(r"\D", "", str(s))


def write(path, content):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def jsonld(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def parse_price(price):
    n = [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", str(price))]
    n = [x for x in n if x > 0]
    if not n:
        return 299, 999
    if len(n) == 1:
        return n[0], int(n[0] * 2)
    return min(n), max(n)


def inr(n):
    s = f"{int(n):,}"
    # Indian digit grouping
    d = str(int(n))
    if len(d) > 3:
        head, tail = d[:-3], d[-3:]
        head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
        s = head + "," + tail
    return "\u20b9" + s


def seasonal_label():
    m = TODAY.month
    if m in (4, 5, 6):
        return "Summer peak-season rate"
    if m in (7, 8, 9):
        return "Monsoon-season rate"
    if m in (10, 11):
        return "Festive-season rate"
    return "Winter off-season rate"


def signals(slug):
    h = int(hashlib.md5(f"{slug}-{TODAY_ISO}".encode("utf-8")).hexdigest(), 16)
    return {
        "slots": 2 + h % 3,
        "checks": 6 + (h >> 8) % 11,
        "reply": 5 + (h >> 16) % 6,
        "season": seasonal_label(),
    }


# ----------------------------------------------------------------------------
# STATIC ASSETS (plain strings: no f-string brace escaping needed)
# ----------------------------------------------------------------------------
CSS = """
*{box-sizing:border-box;margin:0;padding:0}
[hidden]{display:none!important}
:root{--g:#16a34a;--gd:#15803d;--r:#dc2626;--t:#111827;--m:#6b7280;--bg:#f9fafb;--bd:#e5e7eb}
html{scroll-behavior:smooth}
body{font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--t);background:var(--bg);padding-bottom:78px}
a{color:var(--gd)}
.w{max-width:760px;margin:0 auto;padding:0 14px}
header.top{background:#fff;border-bottom:1px solid var(--bd);padding:10px 0}
header.top a{font-weight:700;text-decoration:none;color:var(--t);font-size:15px}
nav.bc{font-size:13px;color:var(--m);padding:10px 0 0}
nav.bc a{color:var(--m)}
h1{font-size:25px;line-height:1.25;margin:10px 0 10px;font-weight:800}
h2{font-size:19px;margin:0 0 10px}
.card{background:#fff;border:1px solid var(--bd);border-radius:12px;padding:14px;margin:14px 0}
.answer{background:#f0fdf4;border-left:5px solid var(--g);border-radius:8px;padding:12px 14px;margin:10px 0;font-size:16px}
.badges{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
.badge{background:#fff;border:1px solid var(--bd);border-radius:999px;padding:3px 10px;font-size:12.5px;color:#374151}
.badge.live{border-color:var(--g);color:var(--gd);font-weight:600}
.price{font-size:30px;font-weight:800;color:var(--gd)}
.price s{font-size:17px;color:#9ca3af;font-weight:500;margin-right:6px}
.off{background:var(--r);color:#fff;border-radius:6px;padding:2px 8px;font-size:12px;font-weight:700;vertical-align:middle}
.btn{display:block;text-align:center;background:var(--g);color:#fff!important;font-weight:800;text-decoration:none;border:0;border-radius:10px;padding:14px;font-size:17px;width:100%;cursor:pointer;margin-top:10px}
.btn:hover{background:var(--gd)}
.btn.alt{background:#fff;color:var(--gd)!important;border:2px solid var(--g)}
label{display:block;font-weight:600;margin:10px 0 4px;font-size:14px}
select{width:100%;padding:12px;border:1px solid #cbd5e1;border-radius:8px;font-size:16px;background:#fff}
.step{display:inline-block;background:var(--g);color:#fff;border-radius:50%;width:22px;height:22px;text-align:center;font-size:13px;line-height:22px;margin-right:6px}
.est{font-size:22px;font-weight:800;color:var(--gd);margin-top:10px}
.sponsor{border:2px dashed var(--r);background:#fff7ed}
.sponsor .warn{color:var(--r);font-weight:800;font-size:15px}
.sponsor ul{margin:8px 0 8px 18px;font-size:14.5px}
.vip{border:2px solid #f59e0b;background:#fffbeb}
.vip .code{font-size:22px;font-weight:800;letter-spacing:2px;color:var(--gd);background:#fff;border:2px dashed var(--g);border-radius:8px;text-align:center;padding:10px;margin-top:10px}
.tw{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{border:1px solid var(--bd);padding:8px;text-align:left;vertical-align:top}
th{background:#f3f4f6}
td.bad{color:var(--r)}td.good{color:var(--gd);font-weight:600}
ol.ck{margin-left:20px}ol.ck li{margin:6px 0}
details{border-bottom:1px solid var(--bd);padding:8px 0}
summary{font-weight:600;cursor:pointer}
ul.links{list-style:none;display:grid;grid-template-columns:1fr;gap:6px}
ul.links a{display:block;background:#fff;border:1px solid var(--bd);border-radius:8px;padding:9px 12px;text-decoration:none;font-size:14.5px}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:6px;list-style:none}
.grid a{display:block;background:#fff;border:1px solid var(--bd);border-radius:8px;padding:9px 10px;text-decoration:none;font-size:14px}
footer{background:#111827;color:#d1d5db;padding:20px 0;margin-top:24px;font-size:13.5px}
footer a{color:#86efac}
.sticky{position:fixed;left:0;right:0;bottom:0;display:flex;gap:8px;padding:10px;background:#fff;border-top:1px solid var(--bd);z-index:50}
.sticky a{flex:1;text-align:center;font-weight:800;text-decoration:none;color:#fff;border-radius:10px;padding:13px 6px;font-size:16px}
.sticky .c{background:#0f172a}.sticky .wa{background:var(--g)}
@media(min-width:640px){ul.links{grid-template-columns:1fr 1fr}.grid{grid-template-columns:repeat(3,1fr)}h1{font-size:30px}}
"""

PAGE_JS = """
(function(){
var d=document.body.dataset;
function $(i){return document.getElementById(i);}
var lo=parseFloat(d.min)||299,hi=parseFloat(d.max)||999;
window.EMPIRE_ACTIVE_WA=d.defaultWa;
window.EMPIRE_ACTIVE_PHONE=d.defaultPhone;
window.EMPIRE_COUPON="";
var OFF=parseInt(d.couponOff,10)||150;
function calc(){
  var r=$('req'),t=$('tm');
  if(!r||!r.value||!t||!t.value){return null;}
  var p=Math.round((lo+(hi-lo)*parseFloat(r.value))*parseFloat(t.value)/10)*10;
  if(window.EMPIRE_COUPON){p=Math.max(99,p-OFF);}
  return p;
}
window.updateLead=function(){
  var r=$('req'),t=$('tm');
  if(!r){return;}
  var s2=$('step2');if(s2){s2.hidden=!r.value;}
  var p=calc();
  var out=$('lead-price');
  if(out){out.textContent=p?('\\u2248 \\u20b9'+p.toLocaleString('en-IN')):'Select above to see your price';}
  var rt=r.value?r.options[r.selectedIndex].text:'Not selected';
  var tt=t.value?t.options[t.selectedIndex].text:'Not selected';
  var canon=(document.querySelector('link[rel=canonical]')||{}).href||location.href;
  var msg='\\uD83D\\uDD25 NEW PRIORITY LEAD\\n'+
    'Service: '+d.service+'\\n'+
    'Requirement: '+rt+'\\n'+
    'Preferred time: '+tt+'\\n'+
    'Area: '+d.locality+', Bhubaneswar - '+d.pincode+'\\n'+
    'Landmark: '+d.landmark+'\\n'+
    'Estimated price: '+(p?('\\u20b9'+p.toLocaleString('en-IN')):'Pending')+'\\n'+
    'Coupon: '+(window.EMPIRE_COUPON||'None')+'\\n'+
    'Source: '+canon;
  var href='https://wa.me/'+String(window.EMPIRE_ACTIVE_WA||d.defaultWa).replace(/\\D/g,'')+'?text='+encodeURIComponent(msg);
  var a=$('lead-wa');if(a){a.href=href;}
  var b=$('sticky-wa');if(b){b.href=href;}
  var c=$('sticky-call');
  if(c){c.href='tel:+'+String(window.EMPIRE_ACTIVE_PHONE||d.defaultPhone).replace(/\\D/g,'');}
};
['req','tm'].forEach(function(id){var el=$(id);if(el){el.addEventListener('change',window.updateLead);}});
var sb=$('share-btn');
if(sb){sb.addEventListener('click',function(){
  var canon=(document.querySelector('link[rel=canonical]')||{}).href||location.href;
  var txt='\\u26A0\\uFE0F Bhubaneswar me '+d.service+' ('+d.locality+') ka sahi rate card \\u2013 overcharge se bachiye:\\n'+canon;
  window.open('https://wa.me/?text='+encodeURIComponent(txt),'_blank');
  sb.disabled=true;sb.textContent='\\u23F3 Unlocking...';
  setTimeout(function(){
    window.EMPIRE_COUPON=d.coupon;
    $('vip-code').hidden=false;
    $('vip-code').textContent='\\uD83C\\uDF89 '+d.coupon+' \\u2013 extra \\u20b9'+OFF+' OFF unlocked';
    sb.hidden=true;
    window.updateLead();
  },2500);
});}
window.updateLead();
})();
"""


# ----------------------------------------------------------------------------
# SHARED LAYOUT PIECES
# ----------------------------------------------------------------------------
def schema_graph(url, crumbs, service_name, locality, pincode, lo, hi, faqs):
    graph = [
        {
            "@type": "BreadcrumbList",
            "@id": url + "#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": n, "item": u}
                for i, (n, u) in enumerate(crumbs)
            ],
        },
        {
            "@type": "Service",
            "@id": url + "#service",
            "name": service_name,
            "serviceType": service_name,
            "provider": {"@type": "Organization", "name": SITE_NAME, "url": DOMAIN + "/"},
            "areaServed": [
                {
                    "@type": "City",
                    "name": CITY,
                    "geo": {"@type": "GeoCoordinates", "latitude": GEO_LAT, "longitude": GEO_LON},
                },
                {
                    "@type": "Place",
                    "name": f"{locality}, {CITY}",
                    "address": {
                        "@type": "PostalAddress",
                        "addressLocality": CITY,
                        "addressRegion": STATE,
                        "postalCode": str(pincode),
                        "addressCountry": "IN",
                    },
                },
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "INR",
                "lowPrice": lo,
                "highPrice": hi,
            },
        },
        {
            "@type": "FAQPage",
            "@id": url + "#faq",
            "dateModified": TODAY_ISO,
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": a},
                }
                for q, a in faqs
            ],
        },
    ]
    return {"@context": "https://schema.org", "@graph": graph}


def footer_html():
    sis = " &middot; ".join(f'<a href="{e(u)}">{e(n)}</a>' for n, u in SISTERS)
    return (
        '<footer><div class="w">'
        f"<p><strong>{e(SITE_NAME)}</strong></p>"
        f"<p>Independent price-reference directory for {e(NICHE.lower())} in {CITY}, {STATE}. "
        "Prices are indicative ranges; final quote is confirmed by the technician before work.</p>"
        f"<p style=\"margin-top:10px\"><strong>Sister Bhubaneswar portals:</strong><br>{sis}</p>"
        f'<p style="margin-top:10px"><a href="{DOMAIN}/">Home</a> &middot; Updated: {TODAY_HUMAN}</p>'
        "</div></footer>"
    )


def layout(title, desc, canonical, graph, body_attrs, inner, sticky=True, script=True):
    sticky_html = (
        '<div class="sticky"><a class="c" id="sticky-call" href="tel:+{p}">\U0001F4DE Call Now</a>'
        '<a class="wa" id="sticky-wa" href="https://wa.me/{w}">\U0001F4AC WhatsApp</a></div>'
    )
    return f"""<!DOCTYPE html>
<html lang="en-IN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(SITE_NAME)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:locale" content="en_IN">
<meta name="twitter:card" content="summary">
<meta name="geo.region" content="IN-OD">
<meta name="geo.placename" content="{CITY}">
<script type="application/ld+json">{jsonld(graph)}</script>
<style>{CSS}</style>
</head>
<body{body_attrs}>
<header class="top"><div class="w"><a href="{DOMAIN}/">\U0001F527 {e(SITE_NAME)}</a></div></header>
{inner}
{footer_html()}
{{STICKY}}
{{SCRIPT}}
</body>
</html>
""".replace("{STICKY}", "{STICKY_PLACE}").replace("{SCRIPT}", "{SCRIPT_PLACE}"), sticky_html


def assemble(title, desc, canonical, graph, body_attrs, inner, sticky_vars=None, script=False):
    page, sticky_tpl = layout(title, desc, canonical, graph, body_attrs, inner)
    sticky = sticky_tpl.format(p=sticky_vars[0], w=sticky_vars[1]) if sticky_vars else ""
    js = f"<script>{PAGE_JS}</script>" if script else ""
    return page.replace("{STICKY_PLACE}", sticky).replace("{SCRIPT_PLACE}", js)


# ----------------------------------------------------------------------------
# LOAD DATA
# ----------------------------------------------------------------------------
def load():
    with open("data.csv", mode="r", encoding="utf-8") as f:
        rows = [dict((k.strip(), (v or "").strip()) for k, v in r.items()) for r in csv.DictReader(f)]
    seen, clean = set(), []
    for r in rows:
        s = slugify(r["slug"])
        if not s or s in seen:
            continue
        seen.add(s)
        r["slug"] = s
        clean.append(r)
    return clean


# ----------------------------------------------------------------------------
# PAGE BUILDERS
# ----------------------------------------------------------------------------
def build_service_page(r, by_loc, by_svc):
    slug, service, loc = r["slug"], r["service"], r["locality"]
    pin, landmark = r["pincode"], r["landmark"]
    url = f"{DOMAIN}/{slug}/"
    area_url = f"{DOMAIN}/area/{slugify(loc)}/"
    pin_url = f"{DOMAIN}/pincode/{pin}/"
    lo, hi = parse_price(r["price_range"])
    anchor = int(round(hi * 1.4 / 10.0) * 10)
    sg = signals(slug)
    wa = digits(r["whatsapp"]) or digits(r["phone"])
    ph = digits(r["phone"]) or wa

    rng = random.Random(slug)
    same_loc = [x for x in by_loc[loc] if x["slug"] != slug and x["service"] != service]
    seen_svc, uniq = set(), []
    for x in same_loc:
        if x["service"] not in seen_svc:
            seen_svc.add(x["service"])
            uniq.append(x)
    rel_services = rng.sample(uniq, min(3, len(uniq)))
    same_svc = [x for x in by_svc[service] if x["locality"] != loc]
    seen_loc, uniq2 = set(), []
    for x in same_svc:
        if x["locality"] not in seen_loc:
            seen_loc.add(x["locality"])
            uniq2.append(x)
    rel_locs = rng.sample(uniq2, min(3, len(uniq2)))

    title = f"{service} in {loc}, {CITY} {pin} | {r['price_range']} | {r['turnaround']}"
    desc = (
        f"{service} in {loc}, {CITY} ({pin}): {r['price_range']}, near {landmark}. "
        f"Typical turnaround {r['turnaround']}. Compare fair rates before you book."
    )
    answer = (
        f"{service} in {loc}, {CITY} ({pin}) typically costs {r['price_range']}. "
        f"Technicians cover {landmark} and nearby lanes, usually arriving within {r['turnaround']}. "
        f"Confirm the fixed quote on call or WhatsApp before work starts."
    )
    faqs = [(r["faq_q"], r["faq_a"])] if r["faq_q"] and r["faq_a"] else []
    faqs.append((
        f"What is the price of {service.lower()} in {loc}?",
        f"The indicative price range for {service.lower()} in {loc}, {CITY} ({pin}) is {r['price_range']}.",
    ))
    faqs.append((
        f"How fast can {service.lower()} be done in {loc}?",
        f"Typical turnaround in {loc} is {r['turnaround']}, subject to technician availability and spare parts.",
    ))
    crumbs = [
        ("Home", DOMAIN + "/"),
        (f"{loc}", area_url),
        (f"{service} in {loc}", url),
    ]
    graph = schema_graph(url, crumbs, f"{service} in {loc}, {CITY}", loc, pin, lo, hi, faqs)

    faq_html = "".join(
        f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faqs
    )
    rel_s = "".join(
        f'<li><a href="{DOMAIN}/{x["slug"]}/">{e(x["service"])} in {e(loc)}</a></li>' for x in rel_services
    )
    rel_l = "".join(
        f'<li><a href="{DOMAIN}/{x["slug"]}/">{e(service)} in {e(x["locality"])}</a></li>' for x in rel_locs
    )

    over_lo, over_hi = int(hi * 1.6), int(hi * 2.2)
    inner = f"""
<main class="w">
<nav class="bc"><a href="{DOMAIN}/">Home</a> &rsaquo; <a href="{area_url}">{e(loc)}</a> &rsaquo; <a href="{pin_url}">{e(pin)}</a></nav>
<h1>{e(service)} in {e(loc)}, {CITY} ({e(pin)})</h1>
<div class="answer"><strong>Quick answer:</strong> {e(answer)}</div>
<div class="badges">
<span class="badge live">\U0001F7E2 Updated: {TODAY_HUMAN}</span>
<span class="badge live">\u23F1 Est. reply in ~{sg['reply']} min</span>
<span class="badge">\U0001F4C5 ~{sg['slots']} slots usually open today</span>
<span class="badge">\U0001F4CA {sg['checks']} rate checks on this page today (est.)</span>
<span class="badge">\U0001F324 {e(sg['season'])}</span>
</div>

<div id="empire-sponsor-slot">
<section class="card sponsor">
<p class="warn">\u26A0\uFE0F ONLY 1 EXCLUSIVE SPOT LEFT FOR {e(loc.upper())}</p>
<p><strong>Shop owner / technician ho? Ye lead page aapka ho sakta hai.</strong><br>
People search \u201c{e(service.lower())} in {e(loc)}\u201d every day. The calls go to whoever is listed here \u2014 right now that is not you.</p>
<ul>
<li>\u2705 Exclusive page for {e(loc)} \u2014 no competitor listed beside you</li>
<li>\u2705 Pre-qualified WhatsApp leads (service, time, area, price already filled)</li>
<li>\u2705 Priority call + WhatsApp buttons with YOUR number</li>
<li>\u2705 No ad spend, no per-click fees</li>
</ul>
<p>Har missed customer aapke competitor ke paas jaata hai. Spot lock karein:</p>
<a class="btn" href="https://wa.me/{e(EMPIRE_WHATSAPP)}?text={urllib_quote(f'I want the exclusive spot for {service} in {loc} ({pin}) on bbsr-homefix')}">\U0001F4AC Claim {e(loc)} Spot on WhatsApp</a>
</section>
</div>

<section class="card">
<h2>Fair price for {e(service.lower())} in {e(loc)}</h2>
<div class="price"><s>{inr(anchor)}</s>{e(r['price_range'])} <span class="off">Fair-rate guide</span></div>
<p style="color:var(--m);font-size:14px">Typical overcharged quotes reach {inr(anchor)}+. Near {e(landmark)}. Turnaround: {e(r['turnaround'])}.</p>
</section>

<section class="card" id="lead-builder">
<h2>\U0001F525 Get your priority quote in 2 taps</h2>
<label for="req"><span class="step">1</span>What do you need?</label>
<select id="req">
<option value="">Select requirement</option>
<option value="0">Inspection / diagnosis only</option>
<option value="0.4">Standard repair / service</option>
<option value="1">Spare part replacement / major repair</option>
</select>
<div id="step2" hidden>
<label for="tm"><span class="step">2</span>Preferred time?</label>
<select id="tm">
<option value="">Select time</option>
<option value="1.1">Today (urgent)</option>
<option value="1">Tomorrow</option>
<option value="0.95">This weekend</option>
</select>
</div>
<div class="est" id="lead-price">Select above to see your price</div>
<a class="btn" id="lead-wa" href="https://wa.me/{wa}">\U0001F4AC Send Priority Lead on WhatsApp</a>
<a class="btn alt" id="lead-call" href="tel:+{ph}">\U0001F4DE Call {e(r['phone'])}</a>
</section>

<section class="card vip" id="vip-box">
<h2>\U0001F512 VIP \u0915\u0942\u092A\u0928 \u0915\u094B\u0921</h2>
<p>\u092D\u093E\u0908/\u0926\u0940\u0926\u0940, \u0905\u092A\u0928\u0947 Bhubaneswar apartment ya friends ke WhatsApp group me ye rate card share karein \u2014 taaki aapke padosi overcharge se bachein. Share karte hi <strong>{COUPON_CODE}</strong> (extra \u20B9{COUPON_OFF} OFF) 2.5 second me unlock ho jayega.</p>
<button class="btn" id="share-btn" type="button">\U0001F4F2 Group me share karke \u20B9{COUPON_OFF} OFF unlock karein</button>
<div class="code" id="vip-code" hidden></div>
</section>

<section class="card">
<h2>Overcharge protection: fair vs inflated bill</h2>
<div class="tw"><table>
<tr><th>Item</th><th>Common overcharge pattern</th><th>Fair guide ({e(loc)})</th></tr>
<tr><td>Visit / inspection</td><td class="bad">Charged separately, then added to bill</td><td class="good">Confirm free or fixed upfront</td></tr>
<tr><td>Spare parts</td><td class="bad">Unbranded part at branded price</td><td class="good">Ask for part photo + bill</td></tr>
<tr><td>Total bill</td><td class="bad">{inr(over_lo)} \u2013 {inr(over_hi)}</td><td class="good">{e(r['price_range'])}</td></tr>
</table></div>
</section>

<section class="card">
<h2>3-point checklist before you book</h2>
<ol class="ck">
<li>Get a fixed written/WhatsApp quote for {e(service.lower())} before the technician starts.</li>
<li>Ask for the old part back and a bill with the warranty period.</li>
<li>Check the technician covers {e(loc)} / {e(landmark)} to avoid extra travel charges.</li>
</ol>
</section>

<section class="card"><h2>FAQ</h2>{faq_html}</section>

<section class="card">
<h2>More services in {e(loc)}</h2>
<ul class="links">{rel_s}</ul>
<h2 style="margin-top:14px">{e(service)} in nearby localities</h2>
<ul class="links">{rel_l}</ul>
<p style="margin-top:12px;font-size:14px"><a href="{area_url}">All services in {e(loc)}</a> &middot; <a href="{pin_url}">All services in {e(pin)}</a></p>
</section>
</main>
"""
    attrs = (
        f' data-slug="{e(slug)}" data-locality="{e(loc)}" data-service="{e(service)}"'
        f' data-pincode="{e(pin)}" data-landmark="{e(landmark)}" data-default-wa="{e(wa)}"'
        f' data-default-phone="{e(ph)}" data-min="{lo}" data-max="{hi}"'
        f' data-coupon="{COUPON_CODE}" data-coupon-off="{COUPON_OFF}"'
    )
    return assemble(title, desc, url, graph, attrs, inner, (ph, wa), script=True)


def urllib_quote(s):
    from urllib.parse import quote
    return quote(s)


def hub_faq(name, services):
    return [(
        f"Which repair services are listed for {name}?",
        f"Services listed for {name}, {CITY}: " + ", ".join(services[:12]) + ".",
    )]


def build_area_hub(loc, rows, pins):
    url = f"{DOMAIN}/area/{slugify(loc)}/"
    pin = pins[0] if pins else ""
    prices = [parse_price(x["price_range"]) for x in rows]
    lo, hi = min(p[0] for p in prices), max(p[1] for p in prices)
    services = sorted({x["service"] for x in rows})
    title = f"Appliance, AC & RO Repair in {loc}, {CITY} | Rate Guide {TODAY.year}"
    desc = f"{len(rows)} repair price pages for {loc}, {CITY}: {', '.join(services[:4])} and more. Fair rates, turnaround and contacts."
    graph = schema_graph(
        url, [("Home", DOMAIN + "/"), (loc, url)], f"Home appliance repair in {loc}", loc, pin, lo, hi,
        hub_faq(loc, services),
    )
    pin_links = "".join(
        f'<li><a href="{DOMAIN}/pincode/{p}/">Pincode {e(p)}</a></li>' for p in pins
    )
    links = "".join(
        f'<li><a href="{DOMAIN}/{x["slug"]}/">{e(x["service"])} in {e(loc)} \u2013 {e(x["price_range"])}</a></li>'
        for x in sorted(rows, key=lambda z: z["service"])
    )
    inner = f"""
<main class="w">
<nav class="bc"><a href="{DOMAIN}/">Home</a> &rsaquo; {e(loc)}</nav>
<h1>Home Appliance, AC &amp; RO Repair in {e(loc)}, {CITY}</h1>
<div class="answer"><strong>Quick answer:</strong> {e(loc)} has {len(rows)} repair rate pages covering {e(', '.join(services[:5]))}. Indicative prices range from {inr(lo)} to {inr(hi)}. Updated: {TODAY_HUMAN}.</div>
<section class="card"><h2>Pincodes in {e(loc)}</h2><ul class="grid">{pin_links}</ul></section>
<section class="card"><h2>All services in {e(loc)}</h2><ul class="links">{links}</ul></section>
</main>"""
    return assemble(title, desc, url, graph, "", inner)


def build_pin_hub(pin, rows):
    url = f"{DOMAIN}/pincode/{pin}/"
    prices = [parse_price(x["price_range"]) for x in rows]
    lo, hi = min(p[0] for p in prices), max(p[1] for p in prices)
    locs = sorted({x["locality"] for x in rows})
    services = sorted({x["service"] for x in rows})
    title = f"Repair Services in {pin} ({', '.join(locs[:2])}), {CITY} | Rate Guide"
    desc = f"Appliance, AC & RO repair price pages for pincode {pin} ({', '.join(locs[:3])}), {CITY}. Updated {TODAY_HUMAN}."
    graph = schema_graph(
        url, [("Home", DOMAIN + "/"), (f"Pincode {pin}", url)], f"Home appliance repair in {pin}",
        locs[0], pin, lo, hi, hub_faq(f"pincode {pin}", services),
    )
    area_links = "".join(
        f'<li><a href="{DOMAIN}/area/{slugify(l)}/">{e(l)}</a></li>' for l in locs
    )
    links = "".join(
        f'<li><a href="{DOMAIN}/{x["slug"]}/">{e(x["service"])} in {e(x["locality"])} \u2013 {e(x["price_range"])}</a></li>'
        for x in sorted(rows, key=lambda z: (z["locality"], z["service"]))
    )
    inner = f"""
<main class="w">
<nav class="bc"><a href="{DOMAIN}/">Home</a> &rsaquo; Pincode {e(pin)}</nav>
<h1>Repair Services in Pincode {e(pin)}, {CITY}</h1>
<div class="answer"><strong>Quick answer:</strong> Pincode {e(pin)} covers {e(', '.join(locs[:4]))} in {CITY}. {len(rows)} price pages are listed, with indicative rates from {inr(lo)} to {inr(hi)}. Updated: {TODAY_HUMAN}.</div>
<section class="card"><h2>Localities</h2><ul class="grid">{area_links}</ul></section>
<section class="card"><h2>All services in {e(pin)}</h2><ul class="links">{links}</ul></section>
</main>"""
    return assemble(title, desc, url, graph, "", inner)


def build_home(by_loc, by_pin, total):
    url = DOMAIN + "/"
    services = sorted({x["service"] for rows in by_loc.values() for x in rows})
    allp = [parse_price(x["price_range"]) for rows in by_loc.values() for x in rows]
    lo, hi = min(p[0] for p in allp), max(p[1] for p in allp)
    title = f"{SITE_NAME}"
    desc = f"{total:,} verified-style price pages for AC, RO, fridge, washing machine & electrical repair across {len(by_loc)} Bhubaneswar localities. Updated {TODAY_HUMAN}."
    graph = schema_graph(
        url, [("Home", url)], "Home appliance, AC & RO repair in Bhubaneswar", CITY,
        sorted(by_pin)[0], lo, hi, hub_faq(CITY, services),
    )
    area_links = "".join(
        f'<li><a href="{DOMAIN}/area/{slugify(l)}/">{e(l)}</a></li>' for l in sorted(by_loc)
    )
    pin_links = "".join(
        f'<li><a href="{DOMAIN}/pincode/{p}/">{e(p)}</a></li>' for p in sorted(by_pin)
    )
    inner = f"""
<main class="w">
<h1>AC, RO &amp; Appliance Repair Rates in {CITY}</h1>
<div class="answer"><strong>Quick answer:</strong> Browse {total:,} locality-level repair price pages in {CITY}, {STATE}, covering {e(', '.join(services[:6]))}. Rates run from about {inr(lo)} to {inr(hi)}. Updated: {TODAY_HUMAN}.</div>
<section class="card"><h2>Browse by locality</h2><ul class="grid">{area_links}</ul></section>
<section class="card"><h2>Browse by pincode</h2><ul class="grid">{pin_links}</ul></section>
</main>"""
    return assemble(title, desc, url, graph, "", inner)


# ----------------------------------------------------------------------------
# SEO FILES
# ----------------------------------------------------------------------------
def write_sitemaps(urls):
    chunks = [urls[i:i + CHUNK] for i in range(0, len(urls), CHUNK)]
    idx = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for n, ch in enumerate(chunks, 1):
        body = ['<?xml version="1.0" encoding="UTF-8"?>',
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for u in ch:
            body.append(f"<url><loc>{e(u)}</loc><lastmod>{TODAY_ISO}</lastmod></url>")
        body.append("</urlset>")
        write(f"{DIST}/sitemap-{n}.xml", "\n".join(body))
        idx.append(f"<sitemap><loc>{DOMAIN}/sitemap-{n}.xml</loc><lastmod>{TODAY_ISO}</lastmod></sitemap>")
    idx.append("</sitemapindex>")
    write(f"{DIST}/sitemap-index.xml", "\n".join(idx))
    return len(chunks)


def write_robots():
    write(f"{DIST}/robots.txt",
          f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap-index.xml\n")


def write_headers():
    write(f"{DIST}/_headers",
          "/*\n"
          "  X-Robots-Tag: index, follow\n"
          "  X-Content-Type-Options: nosniff\n"
          "  Referrer-Policy: strict-origin-when-cross-origin\n"
          "  Cache-Control: public, max-age=0, must-revalidate\n\n"
          "/*.xml\n"
          "  Cache-Control: public, max-age=3600\n"
          "  X-Robots-Tag: index, follow\n")


def indexnow(urls):
    key = INDEXNOW_KEY
    write(f"{DIST}/{key}.txt", key)
    host = DOMAIN.replace("https://", "")

    def ping():
        try:
            for i in range(0, len(urls), 9000):
                payload = json.dumps({
                    "host": host,
                    "key": key,
                    "keyLocation": f"{DOMAIN}/{key}.txt",
                    "urlList": urls[i:i + 9000],
                }).encode("utf-8")
                req = urllib.request.Request(
                    "https://api.indexnow.org/indexnow", data=payload, method="POST",
                    headers={"Content-Type": "application/json; charset=utf-8"},
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    print(f"IndexNow ping batch {i // 9000 + 1}: HTTP {resp.status}")
        except Exception as ex:  # never fail the build
            print(f"IndexNow ping skipped: {ex}")

    t = threading.Thread(target=ping, daemon=True)
    t.start()
    return t, key


# ----------------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------------
def main():
    if EMPIRE_WHATSAPP == "910000000000":
        print("WARNING: set EMPIRE_WHATSAPP (top of build.py or env var) to your real number.")
    rows = load()
    by_loc, by_svc, by_pin = {}, {}, {}
    for r in rows:
        by_loc.setdefault(r["locality"], []).append(r)
        by_svc.setdefault(r["service"], []).append(r)
        by_pin.setdefault(r["pincode"], []).append(r)

    urls = [DOMAIN + "/"]
    write(f"{DIST}/index.html", build_home(by_loc, by_pin, len(rows)))

    for loc, rs in by_loc.items():
        pins = sorted({x["pincode"] for x in rs})
        write(f"{DIST}/area/{slugify(loc)}/index.html", build_area_hub(loc, rs, pins))
        urls.append(f"{DOMAIN}/area/{slugify(loc)}/")
    for pin, rs in by_pin.items():
        write(f"{DIST}/pincode/{pin}/index.html", build_pin_hub(pin, rs))
        urls.append(f"{DOMAIN}/pincode/{pin}/")

    for i, r in enumerate(rows, 1):
        write(f"{DIST}/{r['slug']}/index.html", build_service_page(r, by_loc, by_svc))
        urls.append(f"{DOMAIN}/{r['slug']}/")
        if i % 1000 == 0:
            print(f"Built {i}/{len(rows)} pages")

    n = write_sitemaps(urls)
    write_robots()
    write_headers()
    if os.environ.get("ENABLE_INDEXNOW") == "1":
        thread, key = indexnow(urls)
        thread.join(timeout=15)
    else:
        key = INDEXNOW_KEY
        write(f"{DIST}/{key}.txt", key)
        print("IndexNow notification skipped (validation mode).")

    print(f"Done: {len(rows)} pages, {len(by_loc)} area hubs, {len(by_pin)} pincode hubs, {n} sitemaps.")
    print(f"IndexNow key file: dist/{key}.txt")
    print("Deploy the dist/ folder to Netlify once.")


if __name__ == "__main__":
    main()
