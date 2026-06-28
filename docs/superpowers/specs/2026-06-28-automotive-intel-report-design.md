# 다믈파워반도체 주간 인텔리전스 리포트 — 설계 문서

- **작성일**: 2026-06-28
- **상태**: 승인됨 (구현 계획 대기)
- **대상 사용자**: 다믈파워반도체 (차량용 전력 반도체 팹리스)

## 1. 목적

다믈파워반도체가 매주 알아야 할 업계 정보를 자동으로 수집·요약·정리하는 프로그램.
인터넷 뉴스/기사/업데이트를 검색하여 경쟁사 동향, 신제품 발표, 산업 전반 뉴스를
하나의 엑셀 리포트로 만든다.

### 회사 프로필 (검색 컨텍스트)
- 차량용 **전력 반도체 전문 팹리스** 기업
- 주요 제품: DC-DC Converter IC, HVAC Motor Driver IC, Power Seat ASIC,
  LED Driver IC, Headlamp Leveling IC, Power IC, Motor Driver IC
- 슬로건: "Let's become Automotive Power Semiconductor Leader"

## 2. 확정된 결정 사항

| 항목 | 결정 |
|------|------|
| 구현 언어 | Python |
| 웹 검색 방식 | Claude API 내장 `web_search` 도구 (검색+요약 일괄) |
| 요약/분류 | Claude API |
| 결과물 | 엑셀 (.xlsx) |
| 실행 방식 | 수동 실행 우선 (추후 자동 스케줄 확장 가능) |
| 리포트 언어 | 한국어 |
| 모델 | `claude-opus-4-8` |
| 검색 도구 버전 | `web_search_20260209` |

## 3. 전체 구조

Python CLI 프로그램. 미리 정의된 검색 주제 목록을 하나씩 Claude API(`web_search`
도구)로 검색→요약→분류시키고, 결과를 모아 엑셀 한 파일로 저장한다.

```
main.py
  → config (주제·경쟁사 목록, 출력 경로, API 키)
  → searcher (주제별 Claude web_search 호출 → 구조화 결과)
  → 결과 취합 · URL 중복 제거
  → report (openpyxl로 엑셀 생성)
  → output/search_report_2026-06-28.xlsx
```

실행: `python main.py` (또는 `python main.py --mock`)

## 4. 구성 요소 (파일별 단일 책임)

### config.py
- 회사 프로필 문자열
- 경쟁사 목록 (Infineon, ST, NXP, TI, Renesas, onsemi, Allegro, Melexis, ROHM 등)
- 검색 주제 정의 (아래 5절)
- 출력 디렉터리 경로, 검색 기간(기본 7일)
- API 키는 환경변수 `ANTHROPIC_API_KEY`에서 로드
- 사용자가 이 파일만 수정하면 검색 범위를 조정할 수 있어야 함

### models.py
`NewsItem` 데이터 모델 (dataclass 또는 pydantic):
- `category` (str) — 카테고리
- `title` (str) — 제목
- `source` (str) — 출처(매체/회사)
- `date` (str) — 발행일
- `url` (str) — 원문 링크
- `summary` (str) — 한국어 요약
- `relevance` (str) — 관련도 (상/중/하)
- `keywords` (list[str]) — 키워드

### searcher.py
- Claude API `messages` 호출 래퍼
- 주제마다 프롬프트: "최근 N일간의 관련 뉴스를 검색하여 구조화된 JSON으로 반환"
- `web_search_20260209` 도구 사용, adaptive thinking, 스트리밍
- structured outputs(`messages.parse()` / `output_config.format`)로 `NewsItem` 리스트 파싱
- 입력: 주제 객체 → 출력: `list[NewsItem]`

### report.py
- `openpyxl`로 엑셀 워크북 생성
- 카테고리별 시트:
  1. 요약 (전체 건수·하이라이트)
  2. 다믈 언급
  3. 경쟁사 동향
  4. 신제품
  5. 산업/기술 동향
- 각 시트: 헤더 스타일, 자동필터, URL 하이퍼링크, 열 너비 조정
- 입력: `list[NewsItem]` → 출력: `.xlsx` 파일 경로

### main.py
- 오케스트레이션: config 로드 → 주제별 검색 → 취합·중복제거 → 엑셀 생성
- 진행 로그 출력 (주제별 진행 상황, 수집 건수)
- `--mock` 플래그 처리

## 5. 검색 주제 (config에서 조정 가능)

1. **다믈파워반도체 직접 언급** — 자사 뉴스, 채용, 수주, 투자
2. **경쟁사 동향** — 주요 글로벌/국내 전력·모터·LED 드라이버 IC 업체
3. **신제품 발표** — automotive power IC / motor driver IC / LED driver IC /
   DC-DC converter 신제품
4. **산업 동향** — 차량용 반도체 시장, EV 전력반도체, SiC/GaN, 48V 트렌드
5. **고객/완성차 동향** (선택)

## 6. 데이터 흐름

```
config.SEARCH_TOPICS
  └─ for topic in topics:
       searcher.search(topic)  ──(Claude web_search)──▶ list[NewsItem]
  └─ aggregate → dedupe(by url) → sort(by category, relevance)
  └─ report.write(items, output_path) → .xlsx
```

## 7. 에러 처리

- **API 키 없음** → 명확한 안내 메시지 후 종료 (exit code 1)
- **API 오류 / 레이트리밋** → 지수 백오프 재시도, 최종 실패 시 해당 주제만
  건너뛰고 나머지 진행 (부분 결과라도 리포트 생성)
- **검색 결과 없음** → 해당 주제 빈 결과로 기록, 다음 주제 진행
- **엑셀 쓰기 실패** → CSV로 폴백 저장
- **긴 응답** → 스트리밍 사용으로 타임아웃 방지

## 8. 테스트

- **`--mock` 모드**: API 호출 없이 사전 정의된 가짜 `NewsItem` 데이터로 엑셀
  생성 (비용 0, 빠른 반복)
- **단위 테스트**:
  - `report.write` — 가짜 데이터로 엑셀 생성, 시트/셀 검증
  - 중복 제거 로직 — 동일 URL 항목 병합 검증
- **통합 스모크 테스트**: 주제 1개만 실제 검색하여 end-to-end 동작 확인

## 9. 향후 확장 (이번 범위 아님 — YAGNI)

- Windows 작업 스케줄러로 주간 자동 실행
- 이메일 자동 발송
- 웹 대시보드
- 별도 검색 API(Google/Bing/NewsAPI) 병행
