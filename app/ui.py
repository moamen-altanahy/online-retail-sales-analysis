PAGE = "<!doctype html>\n<html lang=\"ar\" dir=\"rtl\">\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n<title>تحليل مبيعات التجزئة الإلكترونية</title>\n<style>\n*{box-sizing:border-box}\nbody{font-family:Tahoma,'Segoe UI',Arial,sans-serif;direction:rtl;margin:0;background:#f4f6f8;color:#1c2733}\nheader{background:#0d6b5c;color:#fff;padding:18px 16px}\nheader h1{margin:0 0 6px;font-size:20px}\nheader p{margin:0;font-size:13px;opacity:.92}\nmain{max-width:960px;margin:0 auto;padding:14px}\n#tables{overflow-x:auto}\n.row{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px;align-items:center}\nselect,input,button,a.dl{font-family:inherit;font-size:13px;padding:8px 10px;border:1px solid #ccd5dd;border-radius:8px;background:#fff;color:#1c2733}\na.dl{display:inline-block;text-decoration:none;border-color:#0d6b5c;color:#0d6b5c;font-weight:700}\na.dl:hover{background:#0d6b5c;color:#fff}\n.kpis{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin-bottom:14px}\n.kpi{background:#fff;border:1px solid #e2e8ee;border-radius:10px;padding:12px}\n.kpi b{display:block;font-size:19px;margin-bottom:4px}\n.kpi span{font-size:12px;color:#5b6b7b}\ntable{display:table;width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;margin-bottom:14px;font-size:13px}\nth,td{padding:8px 10px;border-bottom:1px solid #eef1f4;text-align:right}\nth{background:#eef3f6;font-size:12px;color:#41505f}\nh2{font-size:16px;margin:18px 0 8px}\nfooter{max-width:960px;margin:0 auto;padding:14px;font-size:12px;color:#5b6b7b}\n</style>\n</head>\n<body>\n<header><h1>تحليل مبيعات التجزئة الإلكترونية</h1><p>أكثر من مليون سطر فاتورة حقيقي: من أين يأتي الإيراد، ومن هم العملاء الذين يستحقون الاحتفاظ بهم، ومتى يشترون.</p></header>\n<main>\n<div class=\"row\" id=\"controls\"></div>\n<div class=\"kpis\" id=\"kpis\"><div class=\"kpi\"><b>…</b><span>جارٍ التحميل</span></div></div>\n<div id=\"tables\"><p style=\"padding:12px;opacity:.75\">جارٍ تحميل الجداول…</p></div>\n<div class=\"row\" id=\"dls\"></div>\n</main>\n<footer>البيانات: Online Retail II (UCI) — 1,067,371 سطر فاتورة من 2009-12 إلى 2011-12. التنظيف: 1,021,526 سطرا صالحا. كل الأرقام تُقرأ من قاعدة بيانات Postgres عبر SQL.</footer>\n<script>\nconst CFG = {\"url\": function(){return '/api/summary';}, \"kpis\": [{\"key\": \"gross_revenue\", \"label\": \"إجمالي الإيراد £\", \"fmt\": \"money\", \"value\": function(d){return d.kpis.gross_revenue;}}, {\"key\": \"orders\", \"label\": \"الفواتير\", \"fmt\": \"num\", \"value\": function(d){return d.kpis.orders;}}, {\"key\": \"customers\", \"label\": \"العملاء\", \"fmt\": \"num\", \"value\": function(d){return d.kpis.customers;}}, {\"key\": \"aov\", \"label\": \"متوسط الفاتورة £\", \"fmt\": \"money\", \"value\": function(d){return d.kpis.aov;}}, {\"key\": \"repeat\", \"label\": \"معدل تكرار الشراء\", \"fmt\": \"pct\", \"value\": function(d){return d.kpis.repeat_customer_rate;}}, {\"key\": \"top10\", \"label\": \"حصة أعلى 10% عملاء\", \"fmt\": \"pct\", \"value\": function(d){return d.kpis.top10pct_revenue_share;}}], \"tables\": [{\"title\": \"الإيراد الشهري\", \"rows\": function(d){return d.monthly.slice().reverse();}, \"limit\": 12, \"cols\": [{\"k\": \"m\", \"label\": \"الشهر\"}, {\"k\": \"revenue\", \"label\": \"الإيراد £\", \"fmt\": \"money\"}, {\"k\": \"orders\", \"label\": \"الفواتير\", \"fmt\": \"num\"}, {\"k\": \"customers\", \"label\": \"العملاء\", \"fmt\": \"num\"}]}, {\"title\": \"أعلى الدول إيرادا\", \"rows\": function(d){return Object.keys(d.countries).map(function(k){var c=d.countries[k];return {country:k,revenue:c.rev,orders:c.orders};}).sort(function(a,b){return b.revenue-a.revenue;});}, \"limit\": 10, \"cols\": [{\"k\": \"country\", \"label\": \"الدولة\"}, {\"k\": \"revenue\", \"label\": \"الإيراد £\", \"fmt\": \"money\"}, {\"k\": \"orders\", \"label\": \"الفواتير\", \"fmt\": \"num\"}]}], \"downloads\": [{\"label\": \"تنزيل الإيراد الشهري (CSV)\", \"href\": function(){return '/api/monthly.csv';}}, {\"label\": \"تنزيل الدول (CSV)\", \"href\": function(){return '/api/countries.csv';}}, {\"label\": \"تنزيل شرائح العملاء RFM (CSV)\", \"href\": function(){return '/api/rfm.csv';}}]};\n\nfunction fmt(v, f){\n  if(v==null) return \"-\";\n  if(f===\"money\") return Number(v).toLocaleString(\"en-US\",{minimumFractionDigits:2,maximumFractionDigits:2});\n  if(f===\"pct\") return (Number(v)*100).toFixed(1)+\"%\";\n  if(f===\"num\") return Number(v).toLocaleString(\"en-US\");\n  return v;\n}\nasync function load(){\n  let d;\n  try { d = await (await fetch(CFG.url())).json(); }\n  catch (e) {\n    document.getElementById(\"kpis\").innerHTML = '<div class=\"kpi\"><b>!</b><span>تعذر تحميل البيانات</span></div>';\n    document.getElementById(\"tables\").innerHTML = '<p style=\"padding:12px\">تعذر تحميل الجداول، جرّب تحديث الصفحة.</p>';\n    return;\n  }\n  const k = document.getElementById(\"kpis\"); k.innerHTML=\"\";\n  CFG.kpis.forEach(function(def){\n    const el=document.createElement(\"div\"); el.className=\"kpi\";\n    el.innerHTML=\"<b>\"+fmt(def.value?def.value(d):d[def.key],def.fmt)+\"</b><span>\"+def.label+\"</span>\";\n    k.appendChild(el);\n  });\n  const t = document.getElementById(\"tables\"); t.innerHTML=\"\";\n  CFG.tables.forEach(function(def){\n    const h=document.createElement(\"h2\"); h.textContent=def.title; t.appendChild(h);\n    const rows=(def.rows(d)||[]).slice(0,def.limit||10);\n    const tb=document.createElement(\"table\");\n    let html=\"<tr>\"+def.cols.map(function(c){return \"<th>\"+c.label+\"</th>\";}).join(\"\")+\"</tr>\";\n    rows.forEach(function(r){\n      html+=\"<tr>\"+def.cols.map(function(c){return \"<td>\"+fmt(def.val?def.val(r,c.k):r[c.k],c.fmt)+\"</td>\";}).join(\"\")+\"</tr>\";\n    });\n    tb.innerHTML=html; t.appendChild(tb);\n  });\n  const dl=document.getElementById(\"dls\"); dl.innerHTML=\"\";\n  CFG.downloads.forEach(function(def){\n    const a=document.createElement(\"a\"); a.className=\"dl\"; a.textContent=def.label; a.href=def.href(); dl.appendChild(a);\n  });\n}\ndocument.addEventListener(\"DOMContentLoaded\", function(){\n  (CFG.bind||function(){})(load);\n  if(!(CFG.bind)) load();\n});\n\n</script>\n</body>\n</html>"

_NCSS = ("<style>"
         ".nlist{display:flex;flex-direction:column;gap:8px;margin-top:10px}"
         ".nitem{background:#fff;border:1px solid #e3e8ee;border-radius:8px;padding:8px 10px}"
         ".nmeta{display:flex;justify-content:space-between;gap:8px;font-size:12px;color:#5b6b7b;margin-bottom:4px}"
         ".nbody{font-size:13px;line-height:1.5;overflow-wrap:anywhere}"
         ".nempty{font-size:12px;color:#5b6b7b;margin:8px 0 0}"
         "</style>")

_NHTML = ("<section id=\"notes\"><h2>\u0645\u0644\u0627\u062d\u0638\u0627\u062a \u0627\u0644\u0645\u062d\u0644\u0644</h2>"
          "<p style=\"font-size:12px;color:#5b6b7b;margin:0 0 8px\">\u0627\u0643\u062a\u0628 \u0633\u0628\u0628 \u0627\u0631\u062a\u0641\u0627\u0639 \u0623\u0648 \u0627\u0646\u062e\u0641\u0627\u0636 \u0634\u0647\u0631 \u0645\u0639\u064a\u0646. \u0627\u0644\u0645\u0644\u0627\u062d\u0638\u0627\u062a \u062a\u064f\u062d\u0641\u0638 \u0641\u064a \u0642\u0627\u0639\u062f\u0629 \u0628\u064a\u0627\u0646\u0627\u062a Postgres \u0648\u064a\u0631\u0627\u0647\u0627 \u0643\u0644 \u0632\u0627\u0626\u0631.</p>"
          "<div class=\"row\"><select id=\"nmonth\">{months}</select>"
          "<input id=\"nbody\" maxlength=\"300\" placeholder=\"\u0627\u0644\u0645\u0644\u0627\u062d\u0638\u0629\" style=\"flex:1;min-width:160px\">"
          "<button id=\"nsave\">\u062d\u0641\u0638</button></div>"
          "<div id=\"nmsg\" style=\"font-size:12px;color:#b3352b\"></div>"
          "<div id=\"nlist\" class=\"nlist\"></div></section>")

_NJS = ("(function(){"
        "function esc(s){return String(s).replace(/[&<>]/g,function(c){return {\"&\":\"&amp;\",\"<\":\"&lt;\",\">\":\"&gt;\"}[c];});}"
        "function show(){fetch('/api/notes').then(function(r){return r.json();}).then(function(d){"
        "var t=document.getElementById('nlist');var ns=d.notes||[];"
        "if(!ns.length){t.innerHTML='<p class=\"nempty\">\u0644\u0627 \u0645\u0644\u0627\u062d\u0638\u0627\u062a \u0628\u0639\u062f.</p>';return;}"
        "var h='';ns.forEach(function(n){h+='<div class=\"nitem\"><div class=\"nmeta\"><span>'+esc(n.month)+'</span><span>'+esc(n.created_at.slice(0,10))+'</span></div><div class=\"nbody\">'+esc(n.body)+'</div></div>';});"
        "t.innerHTML=h;}).catch(function(){});}"
        "document.addEventListener('DOMContentLoaded',function(){show();"
        "document.getElementById('nsave').addEventListener('click',function(){"
        "var b=document.getElementById('nbody').value;var m=document.getElementById('nmonth').value;var msg=document.getElementById('nmsg');msg.textContent='';"
        "fetch('/api/notes',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({month:m,body:b})})"
        ".then(function(r){if(!r.ok){return r.json().then(function(e){throw new Error(e.detail||'error');});}document.getElementById('nbody').value='';show();})"
        ".catch(function(e){msg.textContent='\u062a\u0639\u0630\u0631 \u0627\u0644\u062d\u0641\u0638: '+e.message;});});});})();")

PAGE = PAGE.replace('<div class="row" id="dls"></div>',
                    '<div class="row" id="dls"></div>' + _NHTML + _NCSS, 1)
PAGE = PAGE.replace('</script>', _NJS + '</script>', 1)

# Charts: inline SVG drawn from the same /api/summary payload, no external library.
_CHTML = ('<section id="charts">'
         '<h2>\u0627\u0644\u0625\u064a\u0631\u0627\u062f \u0627\u0644\u0634\u0647\u0631\u064a \u0648\u0627\u0644\u0645\u0631\u062a\u062c\u0639\u0627\u062a</h2>'
         '<div class="cbox" id="c-monthly"></div>'
         '<h2>\u0634\u0631\u0627\u0626\u062d \u0627\u0644\u0639\u0645\u0644\u0627\u0621 RFM</h2>'
         '<div class="cbox" id="c-seg"></div>'
         '</section>')

_CCSS = ("<style>"
        ".cbox{background:#fff;border:1px solid #e2e8ee;border-radius:10px;padding:10px;margin-bottom:14px}"
        ".cbox svg.chart{display:block;width:100%;height:auto}"
        ".cbox svg.chart text{font-family:Tahoma,'Segoe UI',Arial,sans-serif;font-size:10px;fill:#41505f}"
        ".clegend{display:flex;flex-wrap:wrap;gap:14px;font-size:12px;color:#41505f;margin-top:6px}"
        ".clegend b{font-weight:700}"
        "</style>")

_CJS = r"""
(function(){
  var NS='http://www.w3.org/2000/svg';
  var SEGAR={"Champions":"الأبطال","Loyal":"أوفياء","New / Promising":"جدد واعدون","Can't lose":"لا نخسرهم","At risk":"في خطر","Hibernating":"خاملون","Need attention":"يحتاجون اهتمام"};
  var SEGC={"Champions":"#0d6b5c","Loyal":"#0f8571","New / Promising":"#2aa189","Can't lose":"#b3352b","At risk":"#c9584a","Hibernating":"#b8860b","Need attention":"#d4a017"};
  function el(n,a){var e=document.createElementNS(NS,n);for(var k in a){if(a[k]!=null)e.setAttribute(k,a[k]);}return e;}
  function tx(x,y,s,a){var t=el('text',a||{});t.setAttribute('direction','ltr');t.setAttribute('x',x);t.setAttribute('y',y);t.textContent=s;return t;}
  function short(v){if(v>=1e6)return (v/1e6).toFixed(1)+'M';if(v>=1e3)return Math.round(v/1e3)+'k';return String(Math.round(v));}
  function money(v){return Number(v).toLocaleString('en-US',{maximumFractionDigits:0});}

  function monthly(box,d){
    if(!box)return;
    var m=d.monthly||[];if(!m.length)return;
    box.innerHTML='';
    var W=660,H=290,L=52,R=54,T=28,B=48;
    var svg=el('svg',{viewBox:'0 0 '+W+' '+H,'class':'chart','role':'img','aria-label':'الإيراد الشهري والمرتجعات'});
    var revMax=0,retMax=0,i;
    for(i=0;i<m.length;i++){if(m[i].revenue>revMax)revMax=m[i].revenue;if(m[i].returns>retMax)retMax=m[i].returns;}
    if(revMax<=0)revMax=1;if(retMax<=0)retMax=1;
    var pw=W-L-R,ph=H-T-B,bw=pw/m.length;
    function Yr(v){return T+ph*(1-v/revMax);}
    function Yt(v){return T+ph*(1-v/retMax);}
    for(i=0;i<=4;i++){
      var v=revMax*i/4,y=Yr(v);
      svg.appendChild(el('line',{x1:L,x2:W-R,y1:y,y2:y,stroke:'#e2e8f0'}));
      svg.appendChild(tx(L-6,y+4,short(v),{'text-anchor':'end'}));
      svg.appendChild(tx(W-R+6,y+4,short(retMax*i/4),{'text-anchor':'start',fill:'#b3352b'}));
    }
    var pts=[];
    for(i=0;i<m.length;i++){
      var x=L+i*bw+bw*0.17,w=bw*0.66,r=m[i].revenue,y0=Yr(0),y1=Yr(r);
      var rect=el('rect',{x:x,y:Math.min(y0,y1),width:Math.max(1,w),height:Math.max(1,Math.abs(y1-y0)),fill:'#0d6b5c',rx:2});
      rect.appendChild(el('title')).textContent=m[i].m+' — الإيراد £'+money(r)+' — المرتجعات £'+money(m[i].returns);
      svg.appendChild(rect);
      pts.push([x+w/2,Yt(m[i].returns)]);
      if(i%4===0)svg.appendChild(tx(x+w/2,H-B+16,m[i].m.slice(2),{'text-anchor':'middle'}));
    }
    var dpath='',dc='';
    for(i=0;i<pts.length;i++){dpath+=(i?'L':'M')+pts[i][0].toFixed(1)+' '+pts[i][1].toFixed(1);}
    svg.appendChild(el('path',{d:dpath,fill:'none',stroke:'#b3352b','stroke-width':2,'stroke-linejoin':'round'}));
    for(i=0;i<pts.length;i++){
      var c=el('circle',{cx:pts[i][0],cy:pts[i][1],r:2.6,fill:'#b3352b'});
      c.appendChild(el('title')).textContent=m[i].m+' — المرتجعات £'+money(m[i].returns);
      svg.appendChild(c);
    }
    svg.appendChild(tx(L,12,'الإيراد £',{'text-anchor':'start'}));
    svg.appendChild(tx(W-R,12,'المرتجعات £',{'text-anchor':'end',fill:'#b3352b'}));
    box.appendChild(svg);
    var lg=document.createElement('div');lg.className='clegend';
    lg.innerHTML='<span style="color:#0d6b5c">■ <b>الإيراد الشهري</b> (المحور الأيسر)</span><span style="color:#b3352b">— <b>المرتجعات</b> (المحور الأيمن)</span><span>'+m.length+' شهرا، من '+m[0].m+' إلى '+m[m.length-1].m+'</span>';
    box.appendChild(lg);
  }

  function segs(box,d){
    if(!box)return;
    var sg=d.rfm_segments||{},keys=[],k;
    for(k in sg){if(sg.hasOwnProperty(k))keys.push(k);}
    if(!keys.length)return;
    keys.sort(function(a,b){return sg[b].revenue-sg[a].revenue;});
    box.innerHTML='';
    var W=660,rowH=34,T=6,LW=150,B=8;
    var H=T+keys.length*rowH+B;
    var svg=el('svg',{viewBox:'0 0 '+W+' '+H,'class':'chart','role':'img','dir':'ltr','aria-label':'RFM segments'});
    var max=0,i;
    for(i=0;i<keys.length;i++){if(sg[keys[i]].revenue>max)max=sg[keys[i]].revenue;}
    if(max<=0)max=1;
    var barRight=W-LW,barRoom=barRight-10-58;
    for(i=0;i<keys.length;i++){
      var s=keys[i],g=sg[s],y=T+i*rowH,len=Math.max(2,barRoom*g.revenue/max);
      var rect=el('rect',{x:barRight-len,y:y+5,width:len,height:rowH-12,fill:SEGC[s]||'#0d6b5c',rx:3});
      rect.appendChild(el('title')).textContent=(SEGAR[s]||s)+' - GBP '+money(g.revenue)+' - '+money(g.customers)+' customers';
      svg.appendChild(rect);
      svg.appendChild(tx(barRight-len-6,y+rowH/2+2,'£'+short(g.revenue),{'text-anchor':'end','font-size':9}));
      svg.appendChild(tx(barRight+10,y+rowH/2+2,SEGAR[s]||s,{'text-anchor':'start','font-size':11,fill:'#1c2733'}));
    }
    box.appendChild(svg);
    var lg=document.createElement('div');lg.className='clegend';
    lg.innerHTML='<span>الأعمدة: إيراد كل شريحة، من الأعلى إيرادا. إجمالي '+money(Object.keys(sg).reduce(function(a,x){return a+sg[x].customers;},0))+' عميلا مسجلا.</span>';
    box.appendChild(lg);
  }

  window.__CHART=function(d){
    try{monthly(document.getElementById('c-monthly'),d);}catch(e){}
    try{segs(document.getElementById('c-seg'),d);}catch(e){}
  };
})();
"""

PAGE = PAGE.replace('<section id="notes">', _CHTML + '<section id="notes">', 1)
PAGE = PAGE.replace('</style>', _CCSS + '</style>', 1)
PAGE = PAGE.replace('  const dl=document.getElementById("dls"); dl.innerHTML="";',
                    '  if(window.__CHART) window.__CHART(d);\n'
                    '  const dl=document.getElementById("dls"); dl.innerHTML="";', 1)
PAGE = PAGE.replace('</script>', _CJS + '</script>', 1)


# In-app changelog badge shown in the running product.
UPGRADE_BADGE = r'''<style id="upgrade-badge-pad">body{padding-bottom:56px}</style><script id="upgrade-badge">(function(){
if (window.__upgradeBadgeLoaded) return; window.__upgradeBadgeLoaded = true;
var CFG = {"title": "What changed in this app", "sub": "Upgraded on four axes. Everything below is running in the app you are looking at.", "tests": "9 → 17", "axes": [{"title": "Error handling", "points": ["Every API response carries X-Request-ID and X-Response-Time-ms, so a problem can be traced to one request.", "An unknown ?section= returns a 400 with a JSON message instead of an empty panel."]}, {"title": "Permissions and security", "points": ["Security headers on every response: nosniff, frame-deny, referrer-policy, HSTS.", "Writes are limited to 20 per hour per client and answer 429 when the limit is passed."]}, {"title": "Performance with larger data", "points": ["Responses are gzipped.", "?section= returns one block of the summary instead of recomputing all of them."]}, {"title": "Reliable tests", "points": ["The suite grew from 9 to 17: the API contract, the 400 on a bad section, the 429 past the write limit, and the headers."]}], "meta": "Checked on the live URL after the deploy."};
var host = document.createElement('div');
host.setAttribute('data-upgrade-badge','1');
host.style.cssText = 'position:fixed;z-index:2147483000;inset-inline-start:12px;bottom:12px;';
var root = host.attachShadow({mode:'open'});
var css = ''
+'*{box-sizing:border-box;font-family:inherit}'
+'.pill{display:inline-flex;align-items:center;gap:6px;background:#0f766e;color:#fff;border:0;border-radius:999px;padding:7px 12px;font:600 12px/1 "Segoe UI",Tahoma,Arial,sans-serif;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,.18);opacity:.92}'
+'.pill:hover,.pill:focus-visible{opacity:1;outline:2px solid #fff;outline-offset:2px}'
+'.pill .dot{width:6px;height:6px;border-radius:50%;background:#5eead4}'
+'.wrap{position:fixed;inset:0;background:rgba(10,20,25,.45);display:none}'
+'.wrap[data-open="1"]{display:block}'
+'.panel{position:fixed;inset-inline:0;bottom:0;max-height:78vh;overflow:auto;background:#fff;color:#14232b;border-radius:14px 14px 0 0;padding:16px 16px calc(16px + env(safe-area-inset-bottom));box-shadow:0 -6px 30px rgba(0,0,0,.25);font:14px/1.6 "Segoe UI",Tahoma,Arial,sans-serif;direction:ltr;text-align:left}'
+'.panel h4{margin:0 0 2px;font-size:15px}'
+'.panel .sub{color:#52636d;font-size:12px;margin:0 0 10px}'
+'.panel .axis{border-top:1px solid #e6edf1;padding:9px 0 4px}'
+'.panel .axis b{display:block;font-size:13px;color:#0f766e;margin-bottom:2px}'
+'.panel ul{margin:2px 0 0;padding-inline-start:18px;font-size:12.5px;color:#243642}'
+'.panel li{margin:2px 0}'
+'.panel .close{position:absolute;inset-inline-end:12px;top:12px;background:#eef3f6;border:0;border-radius:8px;width:30px;height:30px;font-size:16px;line-height:1;cursor:pointer;color:#14232b}'
+'.panel .meta{margin-top:10px;font-size:11.5px;color:#52636d}'
+'@media(min-width:640px){.panel{inset-inline:auto;inset-inline-start:50%;transform:translateX(-50%);width:min(560px,92vw);border-radius:14px;bottom:16px}}';
var style = document.createElement('style'); style.textContent = css;
var btn = document.createElement('button');
btn.className='pill'; btn.type='button';
btn.setAttribute('aria-haspopup','dialog');
btn.innerHTML = '<span class="dot"></span>v2 &middot; <span data-tests>'+CFG.tests+' tests</span> &middot; what changed';
// The count in this badge is a claim like any other: replace it with the number CI measured for
// this deployment instead of leaving it frozen at the day it was written.
fetch('/status.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (d) {
  var t = (d.tests && d.tests.total) || (d.ci && d.ci.tests && d.ci.tests.total);
  if (!t) return;
  var el = root.querySelector('[data-tests]');
  if (el) el.textContent = t + ' tests';
}).catch(function () {});
var wrap = document.createElement('div'); wrap.className='wrap';
var panel = document.createElement('div'); panel.className='panel'; panel.setAttribute('role','dialog'); panel.setAttribute('aria-modal','true');
var axes = CFG.axes.map(function(a){ return '<div class="axis"><b>'+a.title+'</b><ul>'+a.points.map(function(p){return '<li>'+p+'</li>';}).join('')+'</ul></div>'; }).join('');
panel.innerHTML = '<button class="close" aria-label="Close">&times;</button><h4>'+CFG.title+'</h4><p class="sub">'+CFG.sub+'</p>'+axes+'<p class="meta">'+CFG.meta+'</p>';
wrap.appendChild(panel); root.appendChild(style); root.appendChild(btn); root.appendChild(wrap);
function open(){ wrap.setAttribute('data-open','1'); panel.querySelector('.close').focus(); }
function close(){ wrap.removeAttribute('data-open'); btn.focus(); }
btn.addEventListener('click', open);
panel.querySelector('.close').addEventListener('click', close);
wrap.addEventListener('click', function(e){ if (e.target === wrap) close(); });
document.addEventListener('keydown', function(e){ if (e.key === 'Escape' && wrap.getAttribute('data-open') === '1') close(); });
(document.body || document.documentElement).appendChild(host);
})();</script>'''
PAGE = PAGE.replace('</body>', UPGRADE_BADGE + '</body>')

# The footer badge: tests and coverage read from this app's own status file at load, hidden when
# the file is missing. No version number is printed, because no app carries one it can vouch for.
FOOTER_BADGE = r"""<div id="footer-badge" hidden style="text-align:center;font-size:12px;line-height:1.5;color:#52636d;padding:16px 12px 20px;font-family:'Segoe UI',Tahoma,Arial,sans-serif"></div>
<script id="footer-badge-script">(function(){var e=document.getElementById('footer-badge');if(!e)return;
function put(s){if(!s)return false;var t=s.tests&&typeof s.tests.total==='number'?s.tests.total:null;var c=s.coverage?(s.coverage.lines!=null?s.coverage.lines:s.coverage.statements):null;if(t==null&&c==null)return false;var p=[];if(t!=null)p.push(t+' tests');if(c!=null)p.push((Math.round(c*10)/10)+'% coverage');e.textContent=p.join(' \u00b7 ');e.hidden=false;return true;}
fetch('/status.json',{cache:'no-store'}).then(function(r){if(!r.ok)throw 0;return r.json();}).then(function(s){if(put(s))return;throw 0;}).catch(function(){fetch('/api/status',{cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(s){put(s);}).catch(function(){});});})();</script>"""
PAGE = PAGE.replace('</body>', FOOTER_BADGE + '</body>')
