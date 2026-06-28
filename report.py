import csv
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from models import NewsItem

_HEADER_FILL = PatternFill("solid", fgColor="305496")
_HEADER_FONT = Font(color="FFFFFF", bold=True)
_COL_WIDTHS = [14, 40, 16, 12, 8, 60, 24, 40]


def _ensure_dir(path: str) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)


def _style_sheet(ws) -> None:
    for col_idx, name in enumerate(NewsItem.COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=name)
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        ws.column_dimensions[get_column_letter(col_idx)].width = _COL_WIDTHS[col_idx - 1]
    ws.auto_filter.ref = f"A1:{get_column_letter(len(NewsItem.COLUMNS))}1"
    ws.freeze_panes = "A2"


def _write_category_sheet(wb, name: str, items: list[NewsItem]) -> None:
    ws = wb.create_sheet(title=name[:31])
    _style_sheet(ws)
    for row_idx, item in enumerate(items, start=2):
        for col_idx, value in enumerate(item.to_row(), start=1):
            ws.cell(row=row_idx, column=col_idx, value=value)
        link = ws.cell(row=row_idx, column=len(NewsItem.COLUMNS))
        if item.url:
            link.hyperlink = item.url
            link.font = Font(color="0563C1", underline="single")


def _write_summary_sheet(wb, items: list[NewsItem]) -> None:
    ws = wb.create_sheet(title="요약", index=0)
    ws["A1"] = "카테고리"
    ws["B1"] = "건수"
    for c in ("A1", "B1"):
        ws[c].fill = _HEADER_FILL
        ws[c].font = _HEADER_FONT
    counts: dict[str, int] = {}
    for item in items:
        counts[item.category] = counts.get(item.category, 0) + 1
    for row_idx, (cat, n) in enumerate(sorted(counts.items()), start=2):
        ws.cell(row=row_idx, column=1, value=cat)
        ws.cell(row=row_idx, column=2, value=n)
    ws.cell(row=len(counts) + 2, column=1, value="총계")
    ws.cell(row=len(counts) + 2, column=2, value=len(items))
    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 10


def _fallback_csv(items: list[NewsItem], xlsx_path: str) -> str:
    csv_path = os.path.splitext(xlsx_path)[0] + ".csv"
    _ensure_dir(csv_path)
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(NewsItem.COLUMNS)
        for item in items:
            writer.writerow(item.to_row())
    return csv_path


def write_report(items: list[NewsItem], output_path: str) -> str:
    try:
        _ensure_dir(output_path)
        wb = Workbook()
        wb.remove(wb.active)
        categories: dict[str, list[NewsItem]] = {}
        for item in items:
            categories.setdefault(item.category, []).append(item)
        for cat in sorted(categories):
            _write_category_sheet(wb, cat, categories[cat])
        _write_summary_sheet(wb, items)
        wb.save(output_path)
        return output_path
    except Exception as exc:  # 엑셀 실패 시 CSV 폴백
        print(f"[경고] 엑셀 저장 실패({exc}), CSV로 폴백합니다.")
        return _fallback_csv(items, output_path)
