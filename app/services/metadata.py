from __future__ import annotations

import re
from typing import Iterable, Optional

from app.core.config import settings


_YEAR_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"(?P<y>\d{1,2})\s*\+?\s*years", re.IGNORECASE),
    re.compile(r"(?P<y>\d{1,2})\s*\+?\s*yrs", re.IGNORECASE),
]


def extract_skills(text: str, keywords: Optional[Iterable[str]] = None) -> list[str]:
    kws = [k.lower() for k in (keywords or settings.SKILL_KEYWORDS)]
    t = text.lower()
    found: list[str] = []
    for k in kws:
        if k in t:
            found.append(k)
    return sorted(set(found))


def extract_years_experience(text: str) -> Optional[int]:
    for pat in _YEAR_PATTERNS:
        m = pat.search(text)
        if m:
            try:
                return int(m.group("y"))
            except ValueError:
                continue
    return None


def extract_location(text: str) -> Optional[str]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    for ln in lines[:30]:
        if ln.lower().startswith("location"):
            _, _, tail = ln.partition(":")
            loc = tail.strip()
            if loc:
                return loc
    return None
