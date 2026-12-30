"""
Build output/fashion_retail_summary.xlsx from the synthetic dataset.

Sheets: KPIs, Category Summary, Monthly Trend, Channel & Returns, Data
Data is synthetic/sample data for portfolio purposes only.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA = PROJECT_ROOT / "data" / "fashion_retail_orders.csv"
OUT = PROJECT_ROOT / "output" / "fashion_retail_summary.xlsx"

HEADER_FILL = PatternFill("solid", fgColor="0F766E")
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(name="Calibri", bold=True, size=14, color="0F766E")
SUBTITLE_FONT = Font(name="Calibri", italic=True, size=10, color="475569")
BOLD = Font(name="Calibri", bold=True, size=11)
INR = '₹#,##0'
INR2 = '₹#,##0.00'
PCT = '0.00%'
NUM = '#,##0'


def style_header(ws, row, ncols):
    for col in range(1, ncols + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 32


def write_table(ws, df, start_row, formats):
    """formats: list of number-format strings (or None) per column."""
    for j, col in enumerate(df.columns, start=1):
        ws.cell(row=start_row, column=j, value=col)
    style_header(ws, start_row, len(df.columns))
    for i, (_, record) in enumerate(df.iterrows(), start=start_row + 1):
        for j, (col, fmt) in enumerate(zip(df.columns, formats), start=1):
            value = record[col]
            if isinstance(value, (np.integer,)):
                value = int(value)
            elif isinstance(value, (np.floating,)):
                value = float(value)
            elif isinstance(value, pd.Timestamp):
                value = value.to_pydatetime().date()
            cell = ws.cell(row=i, column=j, value=value)
            if fmt:
                cell.number_format = fmt
            cell.alignment = Alignment(horizontal="left" if j == 1 else "right")
    ws.freeze_panes = ws.cell(row=start_row + 1, column=1).coordinate
    ws.auto_filter.ref = (f"A{start_row}:{get_column_letter(len(df.columns))}"
                          f"{start_row + len(df)}")
    return start_row + len(df)


def set_widths(ws, widths):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def main() -> None:
    df = pd.read_csv(DATA, parse_dates=["order_date"])
    df["net_revenue"] = np.where(df["returned"], 0.0, df["revenue"])
    df["net_profit"] = np.where(df["returned"], 0.0, df["profit"])
    df["month"] = df["order_date"].dt.to_period("M").dt.to_timestamp()

    wb = Workbook()

    # ---------------- KPIs ----------------
    ws = wb.active
    ws.title = "KPIs"
    ws["A1"] = "Fashion and Retail Sales Analysis — KPI Summary"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = ("Synthetic / sample data generated with a fixed seed for portfolio "
                "purposes. Not real company data.")
    ws["A2"].font = SUBTITLE_FONT
    ws["A3"] = (f"Period: {df['order_date'].min().date()} to {df['order_date'].max().date()}  |  "
                "Net revenue excludes returned orders.")
    ws["A3"].font = SUBTITLE_FONT

    net_revenue = df["net_revenue"].sum()
    kpi_rows = [
        ("Total orders", len(df), NUM),
        ("Total units sold", int(df["units"].sum()), NUM),
        ("Gross revenue (before returns)", df["revenue"].sum(), INR),
        ("Net revenue (excl. returned orders)", net_revenue, INR),
        ("Revenue lost to returns", df.loc[df["returned"], "revenue"].sum(), INR),
        ("Returned orders", int(df["returned"].sum()), NUM),
        ("Return rate", df["returned"].mean(), PCT),
        ("Average order value (net)", net_revenue / len(df), INR),
        ("Average discount", df["discount_pct"].mean(), PCT),
        ("Net profit (excl. returned orders)", df["net_profit"].sum(), INR),
        ("Net profit margin", df["net_profit"].sum() / net_revenue, PCT),
        ("Online share of net revenue",
         df.loc[df["channel"] == "Online", "net_revenue"].sum() / net_revenue, PCT),
        ("Store share of net revenue",
         df.loc[df["channel"] == "Store", "net_revenue"].sum() / net_revenue, PCT),
    ]
    ws["A5"], ws["B5"] = "Metric", "Value"
    style_header(ws, 5, 2)
    for i, (label, value, fmt) in enumerate(kpi_rows, start=6):
        ws.cell(row=i, column=1, value=label)
        cell = ws.cell(row=i, column=2, value=float(value) if not isinstance(value, int) else value)
        cell.number_format = fmt
        cell.alignment = Alignment(horizontal="right")
        if i % 2 == 0:
            for col in (1, 2):
                ws.cell(row=i, column=col).fill = PatternFill("solid", fgColor="F0FDF9")
    set_widths(ws, [44, 22])
    ws.freeze_panes = "A6"
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    # ---------------- Category Summary ----------------
    cat = (df.groupby("category")
             .agg(orders=("order_id", "count"), units=("units", "sum"),
                  gross_revenue=("revenue", "sum"), net_revenue=("net_revenue", "sum"),
                  net_profit=("net_profit", "sum"), returned=("returned", "sum"),
                  avg_discount=("discount_pct", "mean"))
             .reset_index())
    cat["return_rate"] = cat["returned"] / cat["orders"]
    cat["net_revenue_share"] = cat["net_revenue"] / net_revenue
    cat["aov_net"] = cat["net_revenue"] / cat["orders"]
    cat = cat.sort_values("net_revenue", ascending=False)[[
        "category", "orders", "units", "gross_revenue", "net_revenue",
        "net_revenue_share", "net_profit", "aov_net", "avg_discount",
        "returned", "return_rate"]]
    cat.columns = ["Category", "Orders", "Units", "Gross Revenue (₹)", "Net Revenue (₹)",
                   "Net Revenue Share", "Net Profit (₹)", "Avg Order Value, Net (₹)",
                   "Avg Discount", "Returned Orders", "Return Rate"]
    ws = wb.create_sheet("Category Summary")
    ws["A1"] = "Category Summary (sorted by net revenue)"; ws["A1"].font = TITLE_FONT
    end = write_table(ws, cat, 3, [None, NUM, NUM, INR, INR, PCT, INR, INR, PCT, NUM, PCT])
    ws.conditional_formatting.add(f"K4:K{end}", ColorScaleRule(
        start_type="min", start_color="F0FDF9", end_type="max", end_color="FCA5A5"))
    set_widths(ws, [20, 10, 10, 18, 18, 16, 16, 20, 13, 15, 13])

    # ---------------- Monthly Trend ----------------
    monthly = (df.groupby("month")
                 .agg(orders=("order_id", "count"), gross_revenue=("revenue", "sum"),
                      net_revenue=("net_revenue", "sum"), returned=("returned", "sum"),
                      avg_discount=("discount_pct", "mean"))
                 .reset_index())
    monthly["return_rate"] = monthly["returned"] / monthly["orders"]
    monthly["aov_net"] = monthly["net_revenue"] / monthly["orders"]
    monthly["month"] = monthly["month"].dt.strftime("%Y-%m")
    monthly = monthly[["month", "orders", "gross_revenue", "net_revenue",
                       "aov_net", "avg_discount", "returned", "return_rate"]]
    monthly.columns = ["Month", "Orders", "Gross Revenue (₹)", "Net Revenue (₹)",
                       "Avg Order Value, Net (₹)", "Avg Discount",
                       "Returned Orders", "Return Rate"]
    ws = wb.create_sheet("Monthly Trend")
    ws["A1"] = "Monthly Trend"; ws["A1"].font = TITLE_FONT
    end = write_table(ws, monthly, 3, [None, NUM, INR, INR, INR, PCT, NUM, PCT])
    ws.conditional_formatting.add(f"D4:D{end}", ColorScaleRule(
        start_type="min", start_color="F0FDF9", end_type="max", end_color="5EEAD4"))
    set_widths(ws, [12, 10, 18, 18, 20, 13, 15, 13])

    # ---------------- Channel & Returns ----------------
    chan = (df.groupby("channel")
              .agg(orders=("order_id", "count"), gross_revenue=("revenue", "sum"),
                   net_revenue=("net_revenue", "sum"), returned=("returned", "sum"),
                   avg_discount=("discount_pct", "mean"))
              .reset_index())
    chan["return_rate"] = chan["returned"] / chan["orders"]
    chan["net_revenue_share"] = chan["net_revenue"] / net_revenue
    chan["aov_net"] = chan["net_revenue"] / chan["orders"]
    chan = chan[["channel", "orders", "gross_revenue", "net_revenue",
                 "net_revenue_share", "aov_net", "avg_discount", "returned", "return_rate"]]
    chan.columns = ["Channel", "Orders", "Gross Revenue (₹)", "Net Revenue (₹)",
                    "Net Revenue Share", "Avg Order Value, Net (₹)", "Avg Discount",
                    "Returned Orders", "Return Rate"]
    ws = wb.create_sheet("Channel & Returns")
    ws["A1"] = "Channel Performance"; ws["A1"].font = TITLE_FONT
    end = write_table(ws, chan, 3, [None, NUM, INR, INR, PCT, INR, PCT, NUM, PCT])
    set_widths(ws, [16, 10, 18, 18, 16, 20, 13, 15, 13])

    # Return rate by category x channel, below channel table
    cc = (df.groupby(["category", "channel"])
            .agg(orders=("order_id", "count"), returned=("returned", "sum"))
            .reset_index())
    cc["return_rate"] = cc["returned"] / cc["orders"]
    pivot = cc.pivot(index="category", columns="channel", values="return_rate").reset_index()
    pivot.columns = ["Category", "Online Return Rate", "Store Return Rate"]
    start = end + 3
    ws.cell(row=start - 1, column=1, value="Return Rate by Category and Channel").font = BOLD
    # write_table sets freeze/filter; restore afterwards
    end2 = write_table(ws, pivot, start, [None, PCT, PCT])
    ws.freeze_panes = "A4"
    ws.auto_filter.ref = f"A3:I{end}"
    ws.conditional_formatting.add(f"B{start + 1}:C{end2}", CellIsRule(
        operator="greaterThan", formula=["0.20"],
        fill=PatternFill("solid", fgColor="FECACA")))

    # Return reasons
    reasons = (df.loc[df["returned"], "return_reason"].value_counts()
                 .rename_axis("Return Reason").reset_index(name="Returned Orders"))
    reasons["Share of Returns"] = reasons["Returned Orders"] / reasons["Returned Orders"].sum()
    start = end2 + 3
    ws.cell(row=start - 1, column=1, value="Return Reasons").font = BOLD
    write_table(ws, reasons, start, [None, NUM, PCT])
    ws.freeze_panes = "A4"
    ws.auto_filter.ref = f"A3:I{end}"

    # ---------------- Data ----------------
    raw = pd.read_csv(DATA)
    ws = wb.create_sheet("Data")
    ws["A1"] = "Raw synthetic order data (sample data — not real transactions)"
    ws["A1"].font = TITLE_FONT
    formats = []
    for col in raw.columns:
        if col in ("unit_price", "revenue", "cost", "profit"):
            formats.append(INR2)
        elif col == "discount_pct":
            formats.append(PCT)
        elif col == "units":
            formats.append(NUM)
        else:
            formats.append(None)
    write_table(ws, raw, 3, formats)
    set_widths(ws, [12, 13, 18, 28, 10, 10, 13, 8, 12, 12, 13, 13, 13, 10, 26])

    for sheet in wb.worksheets:
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_setup.orientation = "landscape"
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0
        sheet.print_title_rows = "1:3"

    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print(f"Saved workbook: {OUT} ({OUT.stat().st_size:,} bytes)")
    print(f"Sheets: {wb.sheetnames}")
    print(f"Data rows: {len(raw):,}")


if __name__ == "__main__":
    main()
