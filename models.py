from dataclasses import dataclass, field
from typing import ClassVar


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

    COLUMNS: ClassVar[list[str]] = ["카테고리", "제목", "출처", "날짜", "관련도", "요약", "키워드", "URL"]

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
