# 다믈파워반도체 주간 인텔리전스 리포트

차량용 반도체 업계 뉴스를 Claude 웹서치로 수집·요약해 엑셀 리포트로 만든다.

## 설치
```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

## 사용
```bash
# API 키 설정
export ANTHROPIC_API_KEY=sk-ant-...

# 실제 검색 실행
python main.py

# API 없이 형식 확인(모의 데이터)
python main.py --mock
```

결과: `output/search_report_YYYY-MM-DD.xlsx`

## 검색 주제 조정
`config.py`의 `SEARCH_TOPICS`와 `SEARCH_DAYS`를 수정한다.

## 테스트
```bash
python -m pytest -v
```
