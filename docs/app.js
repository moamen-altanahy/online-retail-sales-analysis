fetch('data/summary.json').then(r=>r.json()).then(D=>{
const st={country:K.store.get('country','ALL'),from:0,to:D.months.length-1,seg:K.store.get('seg','ALL')};
const C=D.countries,M=D.months,gbp=v=>'£'+K.fmt(v),gs=v=>'£'+K.short(v);
const rows=D.rfm.map(r=>({id:r[0],rec:r[1],freq:r[2],mon:r[3],R:r[4],F:r[5],Mm:r[6],seg:r[7],country:r[8]}));
const SEGAR={'Champions':'الأبطال','Loyal':'أوفياء','New / Promising':'جدد واعدون',"Can't lose":'لا نخسرهم','At risk':'في خطر','Hibernating':'خاملون','Need attention':'يحتاجون اهتمام'};
const segName=s=>K.lang==='ar'?SEGAR[s]:s;
const segCls={'Champions':'g','Loyal':'g','New / Promising':'g',"Can't lose":'r','At risk':'r','Hibernating':'y','Need attention':'y'};
function series(){
 const idx=[...Array(st.to-st.from+1)].map((_,i)=>i+st.from);
 if(st.country==='ALL'){return{rev:idx.map(i=>D.monthly[i].revenue),ord:idx.map(i=>D.monthly[i].orders),ret:idx.map(i=>D.monthly[i].returns),lab:idx.map(i=>M[i])}}
 const c=C[st.country];return{rev:idx.map(i=>c.mr[i]),ord:idx.map(i=>c.mo[i]),ret:idx.map(i=>c.mret[i]),lab:idx.map(i=>M[i])}}
function ov(){
 const f=K.$('#f-ov');f.innerHTML='';
 const names=Object.keys(C).sort((a,b)=>C[b].rev-C[a].rev);
 f.append(K.select([['ALL',{ar:'كل الدول',en:'All countries'}]].concat(names.map(n=>[n,n])),st.country,v=>{st.country=v;K.store.set('country',v);ov()}));
 f.append(K.select(M.map((m,i)=>[i,m]),st.from,v=>{st.from=Math.min(+v,st.to);ov()}));
 f.append(K.select(M.map((m,i)=>[i,m]),st.to,v=>{st.to=Math.max(+v,st.from);ov()}));
 f.lastChild.value=st.to;f.children[1].value=st.from;
 const s=series(),rev=s.rev.reduce((a,b)=>a+b,0),ord=s.ord.reduce((a,b)=>a+b,0),ret=s.ret.reduce((a,b)=>a+b,0);
 const full=st.from===0&&st.to===M.length-1,all=st.country==='ALL',cu=all?D.kpis.customers:C[st.country].customers;
 const k=K.$('#k-ov');k.innerHTML='';
 [[{ar:'إيراد إجمالي',en:'Gross revenue'},gbp(rev)],[{ar:'مرتجعات',en:'Returns'},gbp(ret),K.pct(rev?ret/rev:0)+(K.lang==='ar'?' من الإيراد':' of revenue')],[{ar:'فواتير بيع',en:'Sales invoices'},K.fmt(ord)],[{ar:'متوسط الفاتورة',en:'Avg order value'},gbp(ord?rev/ord:0)],
 [{ar:'صافي الإيراد',en:'Net revenue'},gbp(rev-ret)],[{ar:'عملاء مسجلون',en:'Registered customers'},full?K.fmt(cu):'-',full?'':{ar:'للفترة كاملة فقط',en:'full period only'}],[{ar:'متوسط شهري',en:'Monthly average'},gbp(rev/s.rev.length)],[{ar:'أفضل شهر',en:'Best month'},s.lab[s.rev.indexOf(Math.max(...s.rev))],gbp(Math.max(...s.rev))]].forEach(a=>k.append(K.kpi(a[0],a[1],a[2])));
 K.line(K.$('#c-month'),s.lab,[{name:{ar:'إيراد',en:'Revenue'},data:s.rev,color:'#1e40af'},{name:{ar:'مرتجعات',en:'Returns'},data:s.ret,color:'#dc2626'}],{fmt:gs,full:gbp});
 const tp=all?D.top_products.slice(0,10):C[st.country].top;
 K.bars(K.$('#c-prod'),tp.map(p=>({label:p.name||p.sku,value:p.rev})),{fmt:gs});
 K.bars(K.$('#c-ctry'),names.slice(0,10).map(n=>({label:n,value:C[n].rev,color:n===st.country?'#0d9488':null,onclick:()=>{st.country=n;K.store.set('country',n);ov()}})),{fmt:gs});
 const uk=C['United Kingdom'].rev/D.kpis.gross_revenue;
 K.$('#insight').textContent=K.lang==='ar'?`بريطانيا لوحدها ${K.pct(uk)} من الإيراد. أعلى 10% من العملاء بيجيبوا ${K.pct(D.kpis.top10pct_revenue_share)} من إنفاق العملاء المسجلين. نوفمبر هو الذروة في السنتين، والـ ${K.pct(D.kpis.guest_revenue_share)} من الإيراد جاي من فواتير بدون رقم عميل.`:`The UK alone is ${K.pct(uk)} of revenue. The top 10% of customers account for ${K.pct(D.kpis.top10pct_revenue_share)} of registered-customer spend. November is the peak in both years, and ${K.pct(D.kpis.guest_revenue_share)} of revenue comes from invoices with no customer ID.`;
}
let tbl;
function rfm(){
 const k=K.$('#k-seg');k.innerHTML='';const order=Object.keys(D.rfm_segments).sort((a,b)=>D.rfm_segments[b].revenue-D.rfm_segments[a].revenue);
 order.forEach(s=>{const g=D.rfm_segments[s],c=K.kpi(segName(s),K.fmt(g.customers),gs(g.revenue)+(K.lang==='ar'?' | آخر شراء '+g.avg_recency+' يوم':' | last buy '+g.avg_recency+'d'));c.style.cursor='pointer';c.addEventListener('click',()=>{st.seg=s;K.store.set('seg',s);rfm()});if(st.seg===s)c.style.outline='2px solid #0d9488';k.append(c)});
 K.bars(K.$('#c-seg'),order.map(s=>({label:segName(s),value:D.rfm_segments[s].revenue,onclick:()=>{st.seg=s;rfm()}})),{fmt:gs});
 const f=K.$('#f-rfm');f.innerHTML='';f.append(K.select([['ALL',{ar:'كل الشرائح',en:'All segments'}]].concat(order.map(s=>[s,segName(s)])),st.seg,v=>{st.seg=v;K.store.set('seg',v);rfm()}));
 const data=st.seg==='ALL'?rows:rows.filter(r=>r.seg===st.seg);
 tbl=K.table(K.$('#t-rfm'),[{h:{ar:'العميل',en:'Customer'},k:'id',n:1},{h:{ar:'الشريحة',en:'Segment'},v:r=>segName(r.seg),html:r=>`<span class="tag ${segCls[r.seg]}">${segName(r.seg)}</span>`},{h:{ar:'الدولة',en:'Country'},k:'country'},{h:{ar:'أيام منذ آخر شراء',en:'Days since last'},k:'rec',n:1},{h:{ar:'فواتير',en:'Orders'},k:'freq',n:1},{h:{ar:'الإنفاق £',en:'Spend £'},k:'mon',n:1,f:v=>K.fmt(v)},{h:'R',k:'R',n:1},{h:'F',k:'F',n:1},{h:'M',k:'Mm',n:1}],data,{sort:6,file:'rfm-customers.csv'});
}
function coh(){
 const m=D.cohort.matrix,n=m.length;const pctm=m.map(r=>r.map((v,j)=>r[0]?v/r[0]:0));
 const rows2=D.cohort.cohorts.map((c,i)=>pctm[i].slice(0,n-i));
 const wide=Math.max(...rows2.map(r=>r.length));const mat=rows2.map(r=>[...r,...Array(wide-r.length).fill(0)]);
 K.heat(K.$('#c-coh'),mat,D.cohort.cohorts,[...Array(wide)].map((_,j)=>j),{cw:23,ch:20,L:58,every:2,full:v=>K.pct(v,1),labels:(v,i,j)=>j===0?'':Math.round(v*100),color:(v,i,j)=>j>=n-i?'#f1f5f9':`rgba(13,148,136,${.08+v*(j===0?.3:1.6)})`});
 const avg=[...Array(12)].map((_,j0)=>{const j=j0+1;let a=0,c=0;pctm.forEach((r,i)=>{if(j<n-i&&m[i][0]>30){a+=r[j];c++}});return c?a/c:0});
 K.cols(K.$("#c-ret"),avg.map((_,j)=>j+1),[{name:{ar:'احتفاظ',en:'Retention'},data:avg}],{fmt:v=>K.pct(v,0),full:v=>K.pct(v,1),colorFn:()=>'#0d9488'});
}
function tm(){
 const wd=K.lang==='ar'?['الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت','الأحد']:['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];
 K.heat(K.$('#c-heat'),D.weekday_hour,wd,[...Array(24)].map((_,h)=>h),{cw:22,ch:26,L:58,every:2,full:gbp});
 K.cols(K.$('#c-wd'),wd,[{name:'£',data:D.weekday_hour.map(r=>r.reduce((a,b)=>a+b,0))}],{fmt:gs,full:gbp,colorFn:()=>'#1e40af'});
}
function me(){
 const c=D.cleaning,b=K.$('#m-clean');b.innerHTML='';
 b.append(K.el('h3',{},[K.lang==='ar'?'سجل التنظيف (أرقام حقيقية من الملف)':'Cleaning log (real counts from the file)']));
 K.table(b,[{h:{ar:'الخطوة',en:'Step'},k:'a'},{h:{ar:'صفوف',en:'Rows'},k:'b',n:1,f:v=>K.fmt(v)}],[
 {a:K.lang==='ar'?'الصفوف الخام':'Raw rows',b:c.raw_rows},{a:K.lang==='ar'?'حذف بنود ليست منتجات (شحن، رسوم بنك، تعديلات)':'Removed non-product lines (postage, bank charges, adjustments)',b:-c.non_product_rows},{a:K.lang==='ar'?'حذف سعر صفر أو سالب':'Removed zero or negative price',b:-c.zero_or_negative_price_rows},{a:K.lang==='ar'?'حذف صفوف مكررة بالكامل':'Removed exact duplicate rows',b:-c.exact_duplicate_rows},{a:K.lang==='ar'?'صفوف نظيفة':'Clean rows',b:c.clean_rows}],{search:false,pageSize:10,file:'cleaning-log.csv'});
 K.$('#m-method').innerHTML=K.lang==='ar'?`<b>الإيراد</b> = الكمية × السعر للفواتير الموجبة. <b>المرتجعات</b> = الفواتير اللي بتبدأ بحرف C. <b>RFM</b>: تاريخ المرجع ${D.rfm_ref_date}، التقييم بالـ quintiles على ترتيب العملاء. <b>الاحتفاظ</b> = عملاء اشتروا في شهر أول شراء ورجعوا بعد N شهر. كل الأرقام بتتحسب في <code>pipeline.py</code> وبتتراجع في <code>tests/test_pipeline.py</code>.`:`<b>Revenue</b> = quantity × price on positive invoices. <b>Returns</b> = invoices starting with C. <b>RFM</b>: reference date ${D.rfm_ref_date}, quintile scores on customer ranks. <b>Retention</b> = customers active in their first month who buy again N months later. Every number is computed in <code>pipeline.py</code> and checked in <code>tests/test_pipeline.py</code>.`;
}
const sub=()=>K.$('#sub').textContent=K.lang==='ar'?`${K.fmt(D.cleaning.raw_rows)} صف خام من ${D.kpis.date_from} إلى ${D.kpis.date_to}، ${K.fmt(D.kpis.customers)} عميل، ${D.kpis.countries} دولة. مصدر UCI، كله بيتحسب في Python.`:`${K.fmt(D.cleaning.raw_rows)} raw rows from ${D.kpis.date_from} to ${D.kpis.date_to}, ${K.fmt(D.kpis.customers)} customers, ${D.kpis.countries} countries. UCI data, all computed in Python.`;
K.$('#foot').innerHTML=`<span data-ar="البيانات: UCI Machine Learning Repository, Online Retail II (رخصة CC BY 4.0). متجر بريطاني للهدايا، ديسمبر 2009 إلى ديسمبر 2011. الكود مفتوح على GitHub." data-en="Data: UCI Machine Learning Repository, Online Retail II (CC BY 4.0), a UK gift retailer, Dec 2009 to Dec 2011. Open code on GitHub."></span> <a href="https://archive.ics.uci.edu/dataset/502/online+retail+ii">archive.ics.uci.edu</a>`;
K.$('#lang').onclick=()=>K.setLang(K.lang==='ar'?'en':'ar');
const all=()=>{K.i18n();K.$('#lang').textContent=K.lang==='ar'?'English':'العربية';sub();ov();rfm();coh();tm();me()};
K.onLang(()=>{all()});all();K.tabs();
});
