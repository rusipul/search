from models import NewsItem


def test_to_row_orders_fields_and_joins_keywords():
    item = NewsItem(
        category="경쟁사 동향",
        title="Infineon 신제품 발표",
        source="EE Times",
        date="2026-06-25",
        url="https://example.com/a",
        summary="인피니언이 신규 모터 드라이버 IC를 발표했다.",
        relevance="상",
        keywords=["Infineon", "motor driver"],
    )
    assert item.to_row() == [
        "경쟁사 동향",
        "Infineon 신제품 발표",
        "EE Times",
        "2026-06-25",
        "상",
        "인피니언이 신규 모터 드라이버 IC를 발표했다.",
        "Infineon, motor driver",
        "https://example.com/a",
    ]


def test_columns_match_row_length():
    assert len(NewsItem.COLUMNS) == 8
