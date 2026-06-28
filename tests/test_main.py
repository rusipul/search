import os
from openpyxl import load_workbook
from models import NewsItem
import main


def test_run_dedupes_sorts_and_writes(tmp_path, monkeypatch):
    monkeypatch.setattr(main.config, "output_path",
                        lambda today: str(tmp_path / f"r_{today}.xlsx"))
    items = [
        NewsItem("B", "t1", "s", "2026-06-25", "https://x/1", "x", "상", []),
        NewsItem("A", "t2", "s", "2026-06-25", "https://x/1", "dup", "상", []),
        NewsItem("A", "t3", "s", "2026-06-25", "https://x/2", "x", "중", []),
    ]
    out = main.run(items, "2026-06-28")
    assert os.path.exists(out)
    wb = load_workbook(out)
    assert "요약" in wb.sheetnames
    # url https://x/1 중복 1건 제거 → 총 2건
    assert wb["요약"]["B"][len(wb["요약"]["B"]) - 1].value == 2
