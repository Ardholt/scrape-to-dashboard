"""XLSX dashboard: Data, Summary (live formulas), Run log, with native charts."""
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def build_workbook(rows, log, path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Data"
    head = ["Name", "City", "Trade", "Team", "Rating", "Sources", "Seen"]
    ws.append(head)
    for r in rows:
        ws.append([r["name"], r["city"], r["trade"], r["team"], r["rating"], r["sources"], r["seen"]])
    n = len(rows) + 1
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="2F3E46")
    for i, w in enumerate([30, 12, 14, 8, 8, 34, 6], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:G{n}"

    s = wb.create_sheet("Summary", 0)
    s["A1"] = "Listings dashboard"
    s["A1"].font = Font(bold=True, size=14)
    kp = [
        ("Unique firms", f"=COUNTA(Data!A2:A{n})"),
        ("Average rating", f"=ROUND(AVERAGE(Data!E2:E{n}),2)"),
        ("Total team members", f"=SUM(Data!D2:D{n})"),
        ("Listed on 2+ sites", f'=COUNTIF(Data!G2:G{n},">1")'),
        ("Raw rows scraped", log["dedupe"]["in"]),
        ("Duplicates removed", log["dedupe"]["duplicates_removed"]),
    ]
    for i, (k, v) in enumerate(kp, 3):
        s.cell(i, 1, k)
        s.cell(i, 2, v)
    s.column_dimensions["A"].width = 26
    s.column_dimensions["B"].width = 14
    # per-trade table with formulas
    trades = sorted({r["trade"] for r in rows if r["trade"]})
    top = 11
    s.cell(top, 1, "Trade").font = Font(bold=True)
    s.cell(top, 2, "Firms").font = Font(bold=True)
    s.cell(top, 3, "Avg rating").font = Font(bold=True)
    for i, t in enumerate(trades, top + 1):
        s.cell(i, 1, t)
        s.cell(i, 2, f"=COUNTIF(Data!C2:C{n},A{i})")
        s.cell(i, 3, f'=IFERROR(ROUND(AVERAGEIF(Data!C2:C{n},A{i},Data!E2:E{n}),2),"")')
    if trades:
        ch = BarChart()
        ch.type = "bar"
        ch.title = "Firms per trade"
        ch.legend = None
        last = top + len(trades)
        ch.add_data(Reference(s, min_col=2, min_row=top, max_row=last), titles_from_data=True)
        ch.set_categories(Reference(s, min_col=1, min_row=top + 1, max_row=last))
        ch.height, ch.width = 9, 16
        s.add_chart(ch, "E3")

    lg = wb.create_sheet("Run log")
    lg.append(["Site", "Pages", "Parsed", "Kept", "Dropped"])
    for site, v in log["sites"].items():
        lg.append([site, v["pages"], v["parsed"], v["kept"], v["dropped"]])
    lg.append([])
    lg.append(["Started", log["started"]])
    lg.append(["Status", log["status"]])
    lg.append(["Rows in", log["dedupe"]["in"]])
    lg.append(["Rows out", log["dedupe"]["out"]])
    for c in lg[1]:
        c.font = Font(bold=True)
    lg.column_dimensions["A"].width = 18
    wb.save(path)
