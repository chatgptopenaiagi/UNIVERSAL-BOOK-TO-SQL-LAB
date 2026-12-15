"""The extractor boundary. Native labels are strings and order is insertion order."""
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


@dataclass
class Passage:
    book: str
    chapter: str
    locator: str
    text: str
    verse: str | None = None
    role: str = "paragraph"
    notes: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class Document:
    passages: list[Passage] = field(default_factory=list)
    titles: dict[str, str] = field(default_factory=dict)
    observations: list[dict] = field(default_factory=list)

    def add(self, book, chapter, locator, text, verse=None, role="paragraph", notes=None):
        if not book or not chapter or (verse is not None and not verse):
            raise ValueError(f"Missing native label at {locator}")
        if not isinstance(text, str) or "\x00" in text:
            raise ValueError(f"Text must be a NUL-free Unicode string at {locator}")
        self.passages.append(Passage(book, chapter, locator, text, verse, role, notes or []))
