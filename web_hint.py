# -*- coding: utf-8 -*-
"""선택적 웹 보강 — 실패해도 본 분석은 계속. 공개 명리 일반론 폴백 포함."""
from __future__ import annotations
from typing import List
import re


def fetch_timing_hints(question: str, year: int = 2026, timeout: float = 3.0) -> List[str]:
    """공개 웹에서 짧은 힌트 (네트워크 없거나 실패 시 빈 목록)."""
    try:
        import requests
    except ImportError:
        return []
    q = re.sub(r"\s+", " ", (question or "").strip())[:40]
    query = f"사주 {q} {year} 세운"
    url = "https://duckduckgo.com/html/"
    try:
        r = requests.get(
            url,
            params={"q": query},
            timeout=timeout,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SajuML/1.2"},
        )
        if r.status_code != 200:
            return []
        texts = re.findall(r'class="result__snippet"[^>]*>(.*?)</', r.text, re.S)
        out = []
        ban = ["무료", "카톡", "클릭", "이벤트", "할인", "상담받기", "텔레그램"]
        for t in texts[:6]:
            t = re.sub(r"<[^>]+>", "", t)
            t = re.sub(r"\s+", " ", t).strip()
            if len(t) > 28 and not any(b in t for b in ban):
                out.append(t[:140])
            if len(out) >= 3:
                break
        return out
    except Exception:
        return []


def format_web_hints(hints: List[str]) -> str:
    if not hints:
        return ""
    lines = [
        "### 웹 공개 자료 참고 (보조)",
        "검색으로 본 **일반론**입니다. 회원님 사주 분석·추천 연월일보다 우선하지 않습니다.",
    ]
    for h in hints:
        lines.append(f"- {h}")
    return "\n".join(lines)
