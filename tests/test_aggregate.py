from models import NewsItem
from aggregate import dedupe, sort_items


def _item(url, category="A", relevance="중", title="t"):
    return NewsItem(
        category=category, title=title, source="s", date="2026-06-25",
        url=url, summary="x", relevance=relevance, keywords=[],
    )


def test_dedupe_removes_same_url_keeping_first():
    items = [_item("https://x.com/1", title="first"),
             _item("https://x.com/1 ", title="dup"),
             _item("https://x.com/2", title="other")]
    result = dedupe(items)
    assert [i.title for i in result] == ["first", "other"]


def test_sort_by_category_then_relevance():
    items = [
        _item("u1", category="B", relevance="상"),
        _item("u2", category="A", relevance="하"),
        _item("u3", category="A", relevance="상"),
    ]
    result = sort_items(items)
    assert [(i.category, i.relevance) for i in result] == [
        ("A", "상"), ("A", "하"), ("B", "상"),
    ]


def test_dedupe_keeps_multiple_blank_url_items():
    items = [_item("", title="a"), _item("", title="b"), _item("https://x/1", title="c")]
    result = dedupe(items)
    assert [i.title for i in result] == ["a", "b", "c"]
