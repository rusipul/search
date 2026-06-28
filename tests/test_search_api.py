from searcher import search


class _FakeBlock:
    def __init__(self, text):
        self.type = "text"
        self.text = text


class _FakeMessage:
    def __init__(self, text):
        self.content = [_FakeBlock(text)]


class _FakeStream:
    def __init__(self, text):
        self._text = text
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False
    def get_final_message(self):
        return _FakeMessage(self._text)


class _FakeMessages:
    def __init__(self, text):
        self._text = text
        self.called_with = None
    def stream(self, **kwargs):
        self.called_with = kwargs
        return _FakeStream(self._text)


class _FakeClient:
    def __init__(self, text):
        self.messages = _FakeMessages(text)


def test_search_parses_items_and_sets_category():
    text = '[{"title": "T", "url": "https://x.com/1", "summary": "s", "relevance": "상"}]'
    client = _FakeClient(text)
    items = search({"category": "신제품", "query": "q"}, client, 7, "profile")
    assert len(items) == 1
    assert items[0].category == "신제품"
    assert client.messages.called_with["model"] == "claude-opus-4-8"
    tool_types = [t["type"] for t in client.messages.called_with["tools"]]
    assert "web_search_20260209" in tool_types


def test_search_returns_empty_on_api_error():
    class _BoomClient:
        class messages:
            @staticmethod
            def stream(**kwargs):
                raise RuntimeError("boom")
    items = search({"category": "신제품", "query": "q"}, _BoomClient(), 7, "p")
    assert items == []
