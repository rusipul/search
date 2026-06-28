from searcher import build_prompt, parse_response


def test_build_prompt_includes_query_days_and_json_instruction():
    topic = {"category": "경쟁사 동향", "query": "Infineon 신제품"}
    prompt = build_prompt(topic, 7, "다믈파워반도체는 차량용 전력 반도체 팹리스")
    assert "Infineon 신제품" in prompt
    assert "7" in prompt
    assert "JSON" in prompt
    assert "다믈파워반도체" in prompt


def test_parse_response_extracts_json_array_in_code_fence():
    text = '''결과입니다:
```json
[{"title": "T", "source": "S", "date": "2026-06-25",
  "url": "https://x.com/1", "summary": "요약", "relevance": "상",
  "keywords": ["k1", "k2"]}]
```
이상입니다.'''
    items = parse_response(text, "신제품")
    assert len(items) == 1
    assert items[0].title == "T"
    assert items[0].category == "신제품"
    assert items[0].keywords == ["k1", "k2"]


def test_parse_response_fills_missing_fields():
    text = '[{"title": "only title"}]'
    items = parse_response(text, "산업 동향")
    assert items[0].title == "only title"
    assert items[0].url == ""
    assert items[0].keywords == []
    assert items[0].category == "산업 동향"


def test_parse_response_returns_empty_on_garbage():
    assert parse_response("검색 결과가 없습니다.", "신제품") == []
