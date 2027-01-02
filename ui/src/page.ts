/* The sales page's client script, in TypeScript.
 *
 * Compiled to ui/dist/page.js by `npm run build` and inlined into the page by app/ui.py, so the
 * browser runs this file's output and nothing else. The payload shape is what /api/summary returns.
 */

interface Kpis {
  gross_revenue: number;
  orders: number;
  customers: number;
  aov: number;
  repeat_customer_rate: number;
  top10pct_revenue_share: number;
}

interface MonthRow { m: string; revenue: number; orders: number; customers: number }
interface CountryRow { rev: number; orders: number }
interface Row { [key: string]: string | number }

interface Summary {
  kpis: Kpis;
  monthly: MonthRow[];
  countries: Record<string, CountryRow>;
}

type Fmt = "" | "num" | "money" | "pct";

interface KpiDef { key: string; label: string; fmt: Fmt; value?: (d: Summary) => number | string | null }
interface ColDef { k: string; label: string; fmt?: Fmt }
interface TableDef { title: string; rows: (d: Summary) => Row[]; limit?: number; cols: ColDef[] }
interface DownloadDef { label: string; href: () => string }
interface Cfg {
  url: () => string;
  kpis: KpiDef[];
  tables: TableDef[];
  downloads: DownloadDef[];
  bind?: (load: () => void) => void;
}

function byId(id: string): HTMLElement {
  const el = document.getElementById(id);
  if (!el) throw new Error("missing element #" + id);
  return el;
}

const CFG: Cfg = {
  url: function () { return "/api/summary"; },
  kpis: [
    {key: "gross_revenue", label: "إجمالي الإيراد £", fmt: "money", value: function (d) { return d.kpis.gross_revenue; }},
    {key: "orders", label: "الفواتير", fmt: "num", value: function (d) { return d.kpis.orders; }},
    {key: "customers", label: "العملاء", fmt: "num", value: function (d) { return d.kpis.customers; }},
    {key: "aov", label: "متوسط الفاتورة £", fmt: "money", value: function (d) { return d.kpis.aov; }},
    {key: "repeat", label: "معدل تكرار الشراء", fmt: "pct", value: function (d) { return d.kpis.repeat_customer_rate; }},
    {key: "top10", label: "حصة أعلى 10% عملاء", fmt: "pct", value: function (d) { return d.kpis.top10pct_revenue_share; }}
  ],
  tables: [
    {title: "الإيراد الشهري", rows: function (d) { return d.monthly.slice().reverse() as unknown as Row[]; }, limit: 12,
     cols: [{k: "m", label: "الشهر"}, {k: "revenue", label: "الإيراد £", fmt: "money"},
            {k: "orders", label: "الفواتير", fmt: "num"}, {k: "customers", label: "العملاء", fmt: "num"}]},
    {title: "أعلى الدول إيرادا",
     rows: function (d) {
       return Object.keys(d.countries).map(function (k) {
         const c = d.countries[k];
         return {country: k, revenue: c.rev, orders: c.orders} as Row;
       }).sort(function (a, b) { return (b.revenue as number) - (a.revenue as number); });
     },
     limit: 10,
     cols: [{k: "country", label: "الدولة"}, {k: "revenue", label: "الإيراد £", fmt: "money"}, {k: "orders", label: "الفواتير", fmt: "num"}]}
  ],
  downloads: [
    {label: "تنزيل الإيراد الشهري (CSV)", href: function () { return "/api/monthly.csv"; }},
    {label: "تنزيل الدول (CSV)", href: function () { return "/api/countries.csv"; }},
    {label: "تنزيل شرائح العملاء RFM (CSV)", href: function () { return "/api/rfm.csv"; }}
  ]
};

function fmt(v: unknown, f: Fmt): string {
  if (v == null) return "-";
  if (f === "money") return Number(v).toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2});
  if (f === "pct") return (Number(v) * 100).toFixed(1) + "%";
  if (f === "num") return Number(v).toLocaleString("en-US");
  return String(v);
}

async function load(): Promise<void> {
  let d: Summary;
  try {
    d = await (await fetch(CFG.url())).json() as Summary;
  } catch (e) {
    byId("kpis").innerHTML = '<div class="kpi"><b>!</b><span>تعذر تحميل البيانات</span></div>';
    byId("tables").innerHTML = '<p style="padding:12px">تعذر تحميل الجداول، جرّب تحديث الصفحة.</p>';
    return;
  }
  const k = byId("kpis");
  k.innerHTML = "";
  CFG.kpis.forEach(function (def) {
    const el = document.createElement("div");
    el.className = "kpi";
    el.innerHTML = "<b>" + fmt(def.value ? def.value(d) : "", def.fmt) + "</b><span>" + def.label + "</span>";
    k.appendChild(el);
  });
  const t = byId("tables");
  t.innerHTML = "";
  CFG.tables.forEach(function (def) {
    const h = document.createElement("h2");
    h.textContent = def.title;
    t.appendChild(h);
    const rows = (def.rows(d) || []).slice(0, def.limit || 10);
    const tb = document.createElement("table");
    let html = "<tr>" + def.cols.map(function (c) { return "<th>" + c.label + "</th>"; }).join("") + "</tr>";
    rows.forEach(function (r) {
      html += "<tr>" + def.cols.map(function (c) { return "<td>" + fmt(r[c.k], c.fmt || "") + "</td>"; }).join("") + "</tr>";
    });
    tb.innerHTML = html;
    t.appendChild(tb);
  });
  const dl = byId("dls");
  dl.innerHTML = "";
  CFG.downloads.forEach(function (def) {
    const a = document.createElement("a");
    a.className = "dl";
    a.textContent = def.label;
    a.href = def.href();
    dl.appendChild(a);
  });
}

document.addEventListener("DOMContentLoaded", function () {
  (CFG.bind || function () { /* no binding needed */ })(load);
  if (!CFG.bind) load();
});
