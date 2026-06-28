import os
import sys
from datetime import date

import config
from aggregate import dedupe, sort_items
from report import write_report
from searcher import search


def run(items_source: list, today: str) -> str:
    items = sort_items(dedupe(items_source))
    out = config.output_path(today)
    path = write_report(items, out)
    return path


def collect_live(client) -> list:
    collected = []
    for topic in config.SEARCH_TOPICS:
        print(f"검색 중: {topic['category']} ...")
        found = search(topic, client, config.SEARCH_DAYS, config.COMPANY_PROFILE)
        print(f"  → {len(found)}건 수집")
        collected.extend(found)
    return collected


def main() -> None:
    today = date.today().isoformat()
    mock = "--mock" in sys.argv

    if mock:
        print("[모의 모드] API 호출 없이 가짜 데이터로 리포트를 생성합니다.")
        items = config.MOCK_ITEMS
    else:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            print("오류: 환경변수 ANTHROPIC_API_KEY가 설정되지 않았습니다.")
            sys.exit(1)
        from anthropic import Anthropic
        client = Anthropic()
        items = collect_live(client)

    path = run(items, today)
    print(f"완료: {path} (총 {len(dedupe(items))}건)")


if __name__ == "__main__":
    main()
