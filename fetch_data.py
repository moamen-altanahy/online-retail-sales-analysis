"""Download Online Retail II from UCI and convert it to online_retail_II.csv (needs openpyxl)."""
import urllib.request, zipfile, io, csv, openpyxl
data = urllib.request.urlopen("https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip").read()
z = zipfile.ZipFile(io.BytesIO(data)); z.extract("online_retail_II.xlsx", ".")
wb = openpyxl.load_workbook("online_retail_II.xlsx", read_only=True)
w = csv.writer(open("online_retail_II.csv", "w", newline="")); first = True
for ws in wb.worksheets:
    for i, r in enumerate(ws.iter_rows(values_only=True)):
        if i == 0 and not first: continue
        first = False
        w.writerow([c.isoformat(sep=" ") if hasattr(c, "isoformat") else c for c in r])
