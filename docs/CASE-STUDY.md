# Case study: Online Retail II, where the revenue actually comes from

**Live dashboard.** https://moamen-altanahy.github.io/online-retail-sales-analysis/ ·
**API.** https://online-retail-sales-analysis-nine.vercel.app/docs ·
**Code.** https://github.com/moamen-altanahy/online-retail-sales-analysis

Numbers below come from `status.json` (19 December 2026) and from the pipeline output.

## The problem

A retailer's transaction file answers no question on its own. It has a million lines, cancellations mixed with
sales, a long tail of customers who bought once, and a small group who buy constantly. The questions that matter are
simple — where does revenue come from, who is worth keeping, when do they buy — and a pivot table answers them once
and then rots.

## What was built

An analysis of 1,067,371 real invoice lines from a UK online gift retailer (December 2009 to December 2011): gross
revenue £19,656,735.77 on the clean data, returns £716,715.97 (3.6%) reported separately, 39,523 sales invoices,
5,853 registered customers, a 72.3% repeat-customer rate, the top 10% of customers holding 63.9% of spend, and the
United Kingdom at about 85% of revenue. Every customer is scored 1-5 on recency, frequency and monetary value and
grouped into seven segments; the dashboard filters by country and month range, and the API serves the same numbers
as JSON and CSV with analyst notes stored in Postgres.

## How it is put together

`pipeline.py` builds the cube and the RFM tables; the dashboard is a static page under `docs/` on GitHub Pages; a
FastAPI app serves the same numbers and stores notes. Detail in `docs/ARCHITECTURE.md`; the reasoning in
`docs/DECISIONS.md`.

## The hard parts, and what was done about them

**Cancellations that must not vanish.** Invoices starting with C are pulled out as a returns series rather than
subtracted, so a returns problem is visible instead of buried in a net figure.

**A million lines into a page.** The pipeline reduces the workbook once to a cube, so the page and the API read a
small file instead of scanning a million rows per request. The cost shows in the measured p95: 1079.5 ms over 200
requests on the free host, which is published rather than hidden.

**Segments a salesperson can act on.** RFM is scored 1-5 on each axis over a stated window, so "recent, frequent,
high spend" is explainable. The trade-off is that a segment moves when the window moves.

**Notes with an author.** Commentary is stored as rows with an audit trail, so the human part of the analysis keeps
its provenance.

## Numbers, measured

| Measure | Number | Where it came from |
| --- | --- | --- |
| Tests | 45 (36 unit, 9 end-to-end), 0 failed | `status.json`, 19 December 2026 |
| Coverage | 75.2% statements, branches, functions and lines | the coverage summary of that run |
| Response time | p95 1079.5 ms over 200 requests, 0 errors | the load test in that run |
| Data | 1,067,371 invoice lines, £19,656,735.77 gross, £716,715.97 returns | the pipeline output and the README |
| Customers | 5,853 registered, 72.3% repeat, top 10% = 63.9% of spend | the RFM tables |

## What is deliberately not there

No forecast and no churn model: the request was to explain the past, and a model on two years of one retailer would
be decoration. No restore drill recorded. No staging deployment with its own database.

---

# دراسة حالة: Online Retail II — الإيراد جاي منين فعلًا

**الداشبورد الشغال.** https://moamen-altanahy.github.io/online-retail-sales-analysis/ ·
**الـAPI.** https://online-retail-sales-analysis-nine.vercel.app/docs ·
**الكود.** https://github.com/moamen-altanahy/online-retail-sales-analysis

الأرقام تحت من `status.json` (19 ديسمبر 2026) ومن مخرجات الـpipeline.

## المشكلة

ملف معاملات تاجر مش بيجاوب أي سؤال لوحده: مليون سطر، والملغي متخلط بالبيع، وذيل طويل من عملاء اشتروا مرة، ومجموعة
صغيرة بتشتري دايمًا. الأسئلة المهمة بسيطة — الإيراد جاي منين، مين يستاهل نحافظ عليه، بيشتروا إمتى — والـpivot
بيجاوبها مرة وبعدها بتبوظ.

## إيه اللي اتبنى

تحليل 1,067,371 سطر فاتورة حقيقية من تاجر هدايا أونلاين بريطاني (ديسمبر 2009 لِديسمبر 2011): إيراد إجمالي
£19,656,735.77 على البيانات المنضفة، والمرتجعات £716,715.97 (3.6%) معروضة لوحدها، و39,523 فاتورة بيع، و5,853 عميل
مسجل، وتكرار شراء 72.3%، وأعلى 10% من العملاء بيمثلوا 63.9% من الإنفاق، والمملكة المتحدة حوالي 85% من الإيراد.
وكل عميل متسكور 1-5 في recency وfrequency وmonetary ومتقسّم لسبع شرائح؛ والداشبورد بيفلتر بالبلد ومدى الشهور،
والـAPI بيقدم نفس الأرقام JSON وCSV مع ملاحظات المحلل محفوظة في Postgres.

## إزاي مبني

`pipeline.py` بيبني المكعب وجداول الـRFM؛ والداشبورد صفحة ثابتة في `docs/` على GitHub Pages؛ وتطبيق FastAPI بيقدم
نفس الأرقام وبيخزن الملاحظات. التفاصيل في `docs/ARCHITECTURE.md` والقرارات في `docs/DECISIONS.md`.

## أصعب الحاجات، وإيه اللي اتعمل فيها

**ملغي مش مسموح يختفي.** الفواتير اللي بتبدأ بـC بتطلع كسلسلة مرتجعات مش بتتخصم، فمشكلة المرتجعات بتبان بدل ما
تتدفن في رقم صافي.

**مليون سطر في صفحة.** الـpipeline بيقلّص الملف مرة واحدة لمكعب، فالصفحة والـAPI بيقروا ملف صغير بدل ما يمسحوا
مليون سطر لكل طلب. والتمن بيبان في p95 المقاس: 1079.5 مللي على 200 طلب على الاستضافة المجانية، ومنشور مش مخفي.

**شرائح يقدر مندوب المبيعات يتصرف عليها.** الـRFM متسكور 1-5 على كل محور في مدى معلن، فـ"حديث، متكرر، إنفاق
عالي" حاجة مفهومة. المقابل إن الشريحة بتتحرك لما المدى يتحرك.

**ملاحظات بكاتب.** التعليق محفوظ كسطور بسجل تدقيق، فالجزء البشري من التحليل محتفظ بمصدره.

## الأرقام، مقاسة

| المقياس | الرقم | مصدره |
| --- | --- | --- |
| الاختبارات | 45 (36 unit و9 end-to-end)، صفر فاشل | `status.json`، 19 ديسمبر 2026 |
| التغطية | 75.2% في statements وbranches وfunctions وlines | ملخص التغطية لنفس التشغيل |
| زمن الاستجابة | p95 = 1079.5 مللي على 200 طلب، صفر أخطاء | اختبار الضغط في نفس التشغيل |
| البيانات | 1,067,371 سطر فاتورة، £19,656,735.77 إجمالي، £716,715.97 مرتجعات | مخرجات الـpipeline والـREADME |
| العملاء | 5,853 مسجل، تكرار 72.3%، أعلى 10% = 63.9% من الإنفاق | جداول الـRFM |

## اللي مش موجود بالقصد

مفيش تنبؤ ولا موديل تسرّب: الطلب كان تفسير الماضي، وموديل على سنتين لتاجر واحد هيبقى ديكور. مفيش اختبار استعادة
مسجل. ومفيش بيئة staging بقاعدة بيانات خاصة.
