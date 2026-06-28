# 다믈파워반도체 주간 인텔리전스 리포트 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 매주 차량용 반도체 업계 뉴스를 Claude 웹서치로 수집·요약·분류해 엑셀 리포트로 저장하는 Python CLI 프로그램을 만든다.

**Architecture:** `main.py`가 `config.py`의 검색 주제 목록을 읽어 `searcher.py`(Claude `web_search` 도구)로 주제별 검색을 실행하고, `aggregate.py`로 중복 제거·정렬한 뒤 `report.py`(openpyxl)로 카테고리별 시트를 가진 엑셀 파일을 만든다. 순수 로직(파싱·중복제거·엑셀생성)과 API 호출을 분리해 API 없이도 테스트 가능하게 한다.

**Tech Stack:** Python 3.10+, `anthropic` SDK, `openpyxl`, `pytest`

## Global Constraints

- Python 3.10+ (dataclass, `list[X]` 타입 힌트 사용)
- 모델: `claude-opus-4-8` (verbatim)
- 웹 검색 도구 타입: `web_search_20260209` (verbatim)
- API 키: 환경변수 `ANTHROPIC_API_KEY`에서만 로드 (코드에 하드코딩 금지)
- 리포트 출력 언어: 한국어
- 검색 기본 기간: 최근 7일
- 출력 경로: `output/search_report_YYYY-MM-DD.xlsx`
- API 호출은 스트리밍 사용, `thinking={"type": "adaptive"}`
- 모든 순수 로직 모듈은 API 호출 없이 단위 테스트 가능해야 함

---

### Task 1: 프로젝트 설정 + 데이터 모델

**Files:**
- Create: `requirements.txt`
- Create: `.gitignore`
- Create: `models.py`
- Test: `tests/test_models.py`

**Interfaces:**
- Consumes: (없음)
- Produces:
  - `NewsItem` dataclass — 필드: `category: str`, `title: str`, `source: str`, `date: str`, `url: str`, `summary: str`, `relevance: str`, `keywords: list[str]`
  - `NewsItem.to_row() -> list[str]` — 엑셀 한 행용 값 리스트 반환, 순서: `[category, title, source, date, relevance, summary, ", ".join(keywords), url]`
  - `NewsItem.COLUMNS: list[str]` (클래스 변수) — `["카테고리", "제목", "출처", "날짜", "관련도", "요약", "키워드", "URL"]`

- [ ] **Step 1: 프로젝트 파일 생성**

`requirements.txt`:
```
anthropic
openpyxl
pytest
```

`.gitignore`:
```
__pycache__/
*.pyc
.venv/
venv/
output/
.env
```

- [ ] **Step 2: git 초기화 및 의존성 설치**

Run:
```bash
git init
python -m venv .venv
source .venv/Scripts/activate  # Windows Git Bash: .venv/Scripts/activate
pip install -r requirements.txt
```
Expected: 가상환경 생성, 패키지 설치 성공.

- [ ] **Step 3: 실패하는 테스트 작성**

`tests/test_models.py`:
```python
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
```

- [ ] **Step 4: 테스트 실패 확인**

Run: `python -m pytest tests/test_models.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'models'`

- [ ] **Step 5: 최소 구현**

`models.py`:
```python
from dataclasses import dataclass, field


@dataclass
class NewsItem:
    category: str
    title: str
    source: str
    date: str
    url: str
    summary: str
    relevance: str
    keywords: list[str] = field(default_factory=list)

    COLUMNS = ["카테고리", "제목", "출처", "날짜", "관련도", "요약", "키워드", "URL"]

    def to_row(self) -> list[str]:
        return [
            self.category,
            self.title,
            self.source,
            self.date,
            self.relevance,
            self.summary,
            ", ".join(self.keywords),
            self.url,
        ]
```

- [ ] **Step 6: 테스트 통과 확인**

Run: `python -m pytest tests/test_models.py -v`
Expected: PASS (2 passed)

- [ ] **Step 7: 커밋**

```bash
git add requirements.txt .gitignore models.py tests/test_models.py
git commit -m "feat: add NewsItem model and project setup"
```

---

### Task 2: 취합 — 중복 제거 및 정렬

**Files:**
- Create: `aggregate.py`
- Test: `tests/test_aggregate.py`

**Interfaces:**
- Consumes: `NewsItem` (Task 1)
- Produces:
  - `dedupe(items: list[NewsItem]) -> list[NewsItem]` — 동일 `url` 항목 제거(첫 항목 유지, URL 비교는 앞뒤 공백 제거·소문자), 입력 순서 보존
  - `sort_items(items: list[NewsItem]) -> list[NewsItem]` — `category` 오름차순, 그 안에서 관련도 상>중>하 순으로 정렬

- [ ] **Step 1: 실패하는 테스트 작성**

`tests/test_aggregate.py`:
```python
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
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `python -m pytest tests/test_aggregate.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'aggregate'`

- [ ] **Step 3: 최소 구현**

`aggregate.py`:
```python
from models import NewsItem

_RELEVANCE_ORDER = {"상": 0, "중": 1, "하": 2}


def dedupe(items: list[NewsItem]) -> list[NewsItem]:
    seen = set()
    result = []
    for item in items:
        key = item.url.strip().lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def sort_items(items: list[NewsItem]) -> list[NewsItem]:
    return sorted(
        items,
        key=lambda i: (i.category, _RELEVANCE_ORDER.get(i.relevance, 99)),
    )
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `python -m pytest tests/test_aggregate.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: 커밋**

```bash
git add aggregate.py tests/test_aggregate.py
git commit -m "feat: add dedupe and sort for news items"
```

---

### Task 3: 엑셀 리포트 생성

**Files:**
- Create: `report.py`
- Test: `tests/test_report.py`

**Interfaces:**
- Consumes: `NewsItem` (Task 1)
- Produces:
  - `write_report(items: list[NewsItem], output_path: str) -> str` — 카테고리별 시트 + "요약" 시트를 가진 `.xlsx`를 `output_path`에 저장, 저장 경로 문자열 반환. 디렉터리가 없으면 생성. 엑셀 쓰기 실패 시 같은 경로의 `.csv`로 폴백 저장하고 그 경로 반환.

- [ ] **Step 1: 실패하는 테스트 작성**

`tests/test_report.py`:
```python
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
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `python -m pytest tests/test_report.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'report'`

- [ ] **Step 3: 최소 구현**

`report.py`:
```python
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
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `python -m pytest tests/test_report.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: 커밋**

```bash
git add report.py tests/test_report.py
git commit -m "feat: add excel report writer with category sheets and csv fallback"
```

---

### Task 4: 설정 + 검색 응답 파싱

**Files:**
- Create: `config.py`
- Create: `searcher.py` (이 태스크에서는 파싱·프롬프트 순수 함수만)
- Test: `tests/test_searcher.py`

**Interfaces:**
- Consumes: `NewsItem` (Task 1)
- Produces (config.py):
  - `COMPANY_PROFILE: str`
  - `SEARCH_TOPICS: list[dict]` — 각 dict: `{"category": str, "query": str}`
  - `SEARCH_DAYS: int = 7`
  - `MOCK_ITEMS: list[NewsItem]` — `--mock` 모드용 가짜 데이터(최소 3건, 서로 다른 category)
  - `output_path(today: str) -> str` — `output/search_report_{today}.xlsx` 반환
- Produces (searcher.py):
  - `build_prompt(topic: dict, days: int, company_profile: str) -> str`
  - `parse_response(text: str, category: str) -> list[NewsItem]` — 응답 텍스트에서 JSON 배열을 추출(```json 코드펜스 또는 첫 `[`~마지막 `]`)해 `NewsItem` 리스트로 변환. 파싱 실패 시 빈 리스트 반환. 각 객체 누락 필드는 빈 문자열/빈 리스트로 채움. `category`는 인자값으로 강제.

- [ ] **Step 1: 실패하는 테스트 작성**

`tests/test_searcher.py`:
```python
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
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `python -m pytest tests/test_searcher.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'searcher'`

- [ ] **Step 3: config.py 구현**

`config.py`:
```python
from models import NewsItem

COMPANY_PROFILE = (
    "다믈파워반도체는 차량용 전력 반도체 전문 팹리스 기업이다. "
    "주요 제품: DC-DC Converter IC, HVAC Motor Driver IC, Power Seat ASIC, "
    "LED Driver IC, Headlamp Leveling IC, Power IC, Motor Driver IC."
)

SEARCH_DAYS = 7

SEARCH_TOPICS = [
    {"category": "다믈 언급",
     "query": "다믈파워반도체 OR 'Damul Power Semiconductor' 뉴스 수주 투자 채용"},
    {"category": "경쟁사 동향",
     "query": "automotive power IC motor driver IC LED driver "
              "Infineon STMicroelectronics NXP Texas Instruments Renesas "
              "onsemi Allegro Melexis ROHM news"},
    {"category": "신제품",
     "query": "new automotive power IC OR motor driver IC OR LED driver IC "
              "OR DC-DC converter product announcement"},
    {"category": "산업 동향",
     "query": "automotive semiconductor market EV power semiconductor "
              "SiC GaN 48V trend"},
]

MOCK_ITEMS = [
    NewsItem("다믈 언급", "다믈파워반도체 신규 수주", "전자신문", "2026-06-26",
             "https://example.com/damul1", "다믈파워반도체가 신규 차량용 IC를 수주했다.",
             "상", ["다믈파워반도체", "수주"]),
    NewsItem("경쟁사 동향", "Infineon 모터 드라이버 신제품", "EE Times", "2026-06-25",
             "https://example.com/infineon1", "인피니언이 신규 모터 드라이버 IC를 발표했다.",
             "중", ["Infineon", "motor driver"]),
    NewsItem("산업 동향", "차량용 SiC 시장 성장", "Reuters", "2026-06-24",
             "https://example.com/sic1", "차량용 SiC 전력반도체 시장이 성장세다.",
             "중", ["SiC", "market"]),
]


def output_path(today: str) -> str:
    return f"output/search_report_{today}.xlsx"
```

- [ ] **Step 4: searcher.py 순수 함수 구현**

`searcher.py`:
```python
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
```

- [ ] **Step 5: 테스트 통과 확인**

Run: `python -m pytest tests/test_searcher.py -v`
Expected: PASS (4 passed)

- [ ] **Step 6: 커밋**

```bash
git add config.py searcher.py tests/test_searcher.py
git commit -m "feat: add config and search response parsing"
```

---

### Task 5: Claude 웹서치 호출

**Files:**
- Modify: `searcher.py` (API 호출 함수 추가)
- Test: `tests/test_search_api.py`

**Interfaces:**
- Consumes: `build_prompt`, `parse_response` (Task 4)
- Produces:
  - `search(topic: dict, client, days: int, company_profile: str) -> list[NewsItem]` — `client.messages.stream(...)`로 `web_search_20260209` 도구를 사용해 호출하고, 최종 메시지의 text 블록을 모아 `parse_response`에 넘긴 결과 반환. API 예외 발생 시 빈 리스트 반환(해당 주제 건너뜀).

- [ ] **Step 1: 실패하는 테스트 작성 (가짜 client 사용, 실제 API 미호출)**

`tests/test_search_api.py`:
```python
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
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `python -m pytest tests/test_search_api.py -v`
Expected: FAIL — `ImportError: cannot import name 'search'`

- [ ] **Step 3: searcher.py에 search 추가**

`searcher.py` 상단 import에 추가:
```python
MODEL = "claude-opus-4-8"
WEB_SEARCH_TOOL = {"type": "web_search_20260209", "name": "web_search", "max_uses": 5}
```

파일 끝에 함수 추가:
```python
def _collect_text(message) -> str:
    parts = []
    for block in message.content:
        if getattr(block, "type", None) == "text":
            parts.append(block.text)
    return "\n".join(parts)


def search(topic: dict, client, days: int, company_profile: str) -> list[NewsItem]:
    prompt = build_prompt(topic, days, company_profile)
    try:
        with client.messages.stream(
            model=MODEL,
            max_tokens=8000,
            thinking={"type": "adaptive"},
            tools=[WEB_SEARCH_TOOL],
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            message = stream.get_final_message()
    except Exception as exc:
        print(f"[경고] '{topic['category']}' 검색 실패: {exc}")
        return []
    return parse_response(_collect_text(message), topic["category"])
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `python -m pytest tests/test_search_api.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: 커밋**

```bash
git add searcher.py tests/test_search_api.py
git commit -m "feat: add Claude web_search call in searcher"
```

---

### Task 6: 메인 오케스트레이션 + --mock

**Files:**
- Create: `main.py`
- Test: `tests/test_main.py`

**Interfaces:**
- Consumes: `config`, `searcher.search`, `aggregate.dedupe/sort_items`, `report.write_report`
- Produces:
  - `run(items_source, today: str) -> str` — `items_source`(list[NewsItem])를 dedupe→sort→write_report에 넘기고 저장 경로 반환. (API와 무관한 순수 파이프라인 — 테스트 대상)
  - `collect_live(client) -> list[NewsItem]` — `config.SEARCH_TOPICS`를 순회하며 `searcher.search` 호출, 결과 합산
  - `main()` — `--mock` 플래그 처리, API 키 확인, `Anthropic()` 클라이언트 생성, `run` 호출, 결과 경로 출력

- [ ] **Step 1: 실패하는 테스트 작성**

`tests/test_main.py`:
```python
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
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `python -m pytest tests/test_main.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'main'`

- [ ] **Step 3: main.py 구현**

`main.py`:
```python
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
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `python -m pytest tests/test_main.py -v`
Expected: PASS (1 passed)

- [ ] **Step 5: 전체 테스트 + 모의 실행 스모크**

Run:
```bash
python -m pytest -v
python main.py --mock
```
Expected: 모든 테스트 PASS, `output/search_report_<오늘>.xlsx` 생성, "완료:" 메시지 출력.

- [ ] **Step 6: 커밋**

```bash
git add main.py tests/test_main.py
git commit -m "feat: add main orchestration with mock mode"
```

---

### Task 7: README 및 실제 검색 통합 확인

**Files:**
- Create: `README.md`

**Interfaces:**
- Consumes: 전체 프로그램
- Produces: 사용 설명서

- [ ] **Step 1: README 작성**

`README.md`:
```markdown
# 다믈파워반도체 주간 인텔리전스 리포트

차량용 반도체 업계 뉴스를 Claude 웹서치로 수집·요약해 엑셀 리포트로 만든다.

## 설치
\`\`\`bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
\`\`\`

## 사용
\`\`\`bash
# API 키 설정
export ANTHROPIC_API_KEY=sk-ant-...

# 실제 검색 실행
python main.py

# API 없이 형식 확인(모의 데이터)
python main.py --mock
\`\`\`

결과: \`output/search_report_YYYY-MM-DD.xlsx\`

## 검색 주제 조정
\`config.py\`의 \`SEARCH_TOPICS\`와 \`SEARCH_DAYS\`를 수정한다.

## 테스트
\`\`\`bash
python -m pytest -v
\`\`\`
```

- [ ] **Step 2: 실제 검색 1회 통합 확인 (API 키 필요, 사용자 동의 후)**

Run: `python main.py`
Expected: 주제별 검색 로그 출력 후 `output/`에 엑셀 생성. (API 비용 발생 — 사용자 확인 후 실행)

- [ ] **Step 3: 커밋**

```bash
git add README.md
git commit -m "docs: add README"
```

---

## Self-Review

**1. Spec coverage:**
- 결과물 엑셀(카테고리별 시트) → Task 3 ✓
- Claude 요약/분류 → Task 4(프롬프트)·Task 5(호출) ✓
- 웹서치 도구 `web_search_20260209` → Task 5 ✓
- 수동 실행 → Task 6 `main.py` ✓
- 검색 주제 5종(다믈/경쟁사/신제품/산업) → config.SEARCH_TOPICS (Task 4) ✓ (선택 항목 "고객/완성차"는 YAGNI로 제외, config에서 추가 가능)
- 에러 처리(API키 없음/API오류/결과없음/엑셀폴백) → Task 6/5/4/3 ✓
- 테스트(--mock, 단위, 스모크) → Task 6 Step 5, 각 태스크 ✓
- Python, 환경변수 키, 한국어, 7일, 출력경로 → Global Constraints + 각 태스크 ✓

**2. Placeholder scan:** TBD/TODO 없음. 모든 코드 스텝에 완전한 코드 포함. ✓

**3. Type consistency:** `NewsItem` 필드 순서/이름이 Task 1 정의와 to_row, parse_response, MOCK_ITEMS 전반에서 일치. `search`/`parse_response`/`build_prompt` 시그니처가 Task 4·5·6에서 일치. `write_report(items, output_path)` Task 3·6 일치. ✓
