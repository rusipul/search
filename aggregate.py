from models import NewsItem

_RELEVANCE_ORDER = {"상": 0, "중": 1, "하": 2}


def dedupe(items: list[NewsItem]) -> list[NewsItem]:
    seen = set()
    result = []
    for item in items:
        key = item.url.strip().lower()
        if key and key in seen:
            continue
        if key:
            seen.add(key)
        result.append(item)
    return result


def sort_items(items: list[NewsItem]) -> list[NewsItem]:
    return sorted(
        items,
        key=lambda i: (i.category, _RELEVANCE_ORDER.get(i.relevance, 99)),
    )
