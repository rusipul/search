import os
from openpyxl import load_workbook
from models import NewsItem
from report import write_report


def _items():
    return [
        NewsItem("경쟁사 동향", "T1", "S1", "2026-06-25",
                 "https://x.com/1", "요약1", "상", ["k1"]),
        NewsItem("신제품", "T2", "S2", "2026-06-24",
                 "https://x.com/2", "요약2", "중", ["k2"]),
    ]


def test_write_report_creates_file_with_summary_and_category_sheets(tmp_path):
    out = str(tmp_path / "rep.xlsx")
    result = write_report(_items(), out)
    assert result == out
    assert os.path.exists(out)
    wb = load_workbook(out)
    assert "요약" in wb.sheetnames
    assert "경쟁사 동향" in wb.sheetnames
    assert "신제품" in wb.sheetnames


def test_category_sheet_has_header_and_data(tmp_path):
    out = str(tmp_path / "rep.xlsx")
    write_report(_items(), out)
    wb = load_workbook(out)
    ws = wb["경쟁사 동향"]
    assert [c.value for c in ws[1]] == NewsItem.COLUMNS
    assert ws.cell(row=2, column=2).value == "T1"


def test_creates_missing_output_dir(tmp_path):
    out = str(tmp_path / "nested" / "dir" / "rep.xlsx")
    write_report(_items(), out)
    assert os.path.exists(out)
