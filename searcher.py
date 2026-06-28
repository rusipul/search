import json
import re
from models import NewsItem


def build_prompt(topic: dict, days: int, company_profile: str) -> str:
    return (
        f"당신은 차량용 반도체 시장 애널리스트입니다.\n"
        f"회사 배경: {company_profile}\n\n"
        f"다음 주제에 대해 최근 {days}일 이내의 인터넷 뉴스/기사/발표를 "
        f"웹 검색으로 찾아 주세요.\n"
        f"주제: {topic['query']}\n\n"
        f"찾은 각 항목을 한국어로 요약하고, 아래 형식의 JSON 배열로만 응답하세요.\n"
        f"각 객체 필드: title, source, date(YYYY-MM-DD), url, summary(한국어 2~3문장), "
        f"relevance(상/중/하 — 다믈파워반도체 사업 관련도), keywords(문자열 배열).\n"
        f"검색 결과가 없으면 빈 배열 []을 반환하세요. "
        f"JSON 외의 다른 텍스트는 출력하지 마세요."
    )


def _extract_json_array(text: str) -> str | None:
    fence = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", text, re.DOTALL)
    if fence:
        return fence.group(1)
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end != -1 and end > start:
        return text[start:end + 1]
    return None


def parse_response(text: str, category: str) -> list[NewsItem]:
    raw = _extract_json_array(text)
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    items = []
    for obj in data:
        if not isinstance(obj, dict):
            continue
        items.append(NewsItem(
            category=category,
            title=obj.get("title", ""),
            source=obj.get("source", ""),
            date=obj.get("date", ""),
            url=obj.get("url", ""),
            summary=obj.get("summary", ""),
            relevance=obj.get("relevance", ""),
            keywords=obj.get("keywords", []) or [],
        ))
    return items
