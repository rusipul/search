import os
from models import NewsItem

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))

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
    return os.path.join(_BASE_DIR, "output", f"search_report_{today}.xlsx")
