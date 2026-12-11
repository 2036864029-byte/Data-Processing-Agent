"""页面边缘装饰识别：页眉 / 页脚 / 页码 / URL / 时间戳的唯一判据。

两类信号，职责不同：

- **确定性模式**（`is_furniture_pattern`）：时间戳、URL、`n/m` 页码。
  这些文本本身就是页面装饰，出现一次即可剔除。
- **跨页重复的边缘行**（`repeated_edge_items`）：小字号、位于页面上下边缘、
  且在 ≥3 页重复出现的坐标项。网页打印件、年报的页眉标题都属此类。
  只对坐标项判断：Markdown 回退路径没有字号与位置信息。

`page_furniture` 汇总以上信号 + 既有 `<u>…</u>` 跨页页眉，产出按空白
无关形态归一后的文本集合，供建块阶段在建块前剔除。
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Final

from dataagent.pipeline.merge.merger import MergedPage
from dataagent.pipeline.structure.lines import norm_text
from dataagent.pipeline.structure.models import PageLayout

RUNNING_HEADER_MIN_PAGES: Final[int] = 3
# 页面上下边缘带：取坐标项 y 跨度的比例；正文首行通常仍在带内，
# 因此还必须同时满足“小字号”，避免误删正文。
EDGE_BAND_RATIO: Final[float] = 0.10
SMALL_FONT_RATIO: Final[float] = 0.85
EDGE_MAX_CHARS: Final[int] = 80

_TAG_RE: Final[re.Pattern[str]] = re.compile(r"</?u>")
_TIMESTAMP_RE: Final[re.Pattern[str]] = re.compile(
    r"^\D{0,3}\d{4}\s*[/-]\s*\d{1,2}\s*[/-]\s*\d{1,2}\s+\d{1,2}:\d{2}"
)
_URL_RE: Final[re.Pattern[str]] = re.compile(r"^https?://", re.IGNORECASE)
_PAGE_RATIO_RE: Final[re.Pattern[str]] = re.compile(r"^\d{1,3}\s*/\s*\d{1,3}$")
# 印刷页码 `5-43` / `1-59`：只在页面边缘按此形态剔除，避免误删正文里的日期
# （2024-05-29）或条款区间。两侧最多 3 位数字，排除年份。
_PAGE_DASH_RE: Final[re.Pattern[str]] = re.compile(r"^\d{1,3}\s*[-–—]\s*\d{1,3}$")


def page_furniture(
    pages: Sequence[MergedPage],
    layouts: Mapping[int, PageLayout],
) -> frozenset[str]:
    """文档级页面装饰文本集合（归一后形态）。"""
    return frozenset(
        underline_headers(pages)
        | pattern_lines(pages)
        | repeated_edge_items(layouts)
    )


def norm_header(text: str) -> str:
    return norm_text(_TAG_RE.sub("", text))


def is_furniture_pattern(text: str) -> bool:
    """时间戳 / URL / `n/m` 页码：页面装饰的确定性形态。

    匹配时保留内部空白（时间戳的日期与时间之间有空格），但去掉 `<u>` 标签、
    首尾空白与 Markdown 管道表的前导 `|`。
    """
    candidate = _TAG_RE.sub("", text).strip().lstrip("|").strip()
    if not candidate:
        return False
    return bool(
        _TIMESTAMP_RE.match(candidate)
        or _URL_RE.match(candidate)
        or _PAGE_RATIO_RE.match(candidate)
    )


def underline_headers(pages: Sequence[MergedPage]) -> set[str]:
    """跨页重复的 `<u>…</u>` 行（原 `running_headers`，判据不变）。"""
    counter: Counter[str] = Counter()
    for page in pages:
        seen: set[str] = set()
        for line in page.markdown.splitlines():
            stripped = line.strip()
            if stripped.startswith("<u>") and stripped.endswith("</u>"):
                seen.add(norm_header(stripped))
        counter.update(seen)
    return {text for text, count in counter.items() if count >= RUNNING_HEADER_MIN_PAGES}


def pattern_lines(pages: Sequence[MergedPage]) -> set[str]:
    """Markdown 行中的确定性装饰（时间戳 / URL / 页码）。"""
    found: set[str] = set()
    for page in pages:
        for line in page.markdown.splitlines():
            if line.strip() and is_furniture_pattern(line):
                found.add(norm_header(line))
    return found


def repeated_edge_items(layouts: Mapping[int, PageLayout]) -> set[str]:
    """小字号、位于页面上下边缘、且跨页重复的坐标项。

    同一页内重复出现的同一文本只计一次，避免标题/站名分行被重复放大。
    """
    counter: Counter[str] = Counter()
    patterns: set[str] = set()
    for layout in layouts.values():
        items = layout.items
        if not items:
            continue
        heights = sorted(item.height for item in items if item.height > 0)
        median_height = heights[len(heights) // 2] if heights else 0.0
        ys = [item.y for item in items]
        low, high = min(ys), max(ys)
        band = (high - low) * EDGE_BAND_RATIO if high > low else 0.0
        seen: set[str] = set()
        for item in items:
            text = norm_header(item.text)
            if not text:
                continue
            if is_furniture_pattern(item.text):
                patterns.add(text)
            at_edge = item.y <= low + band or item.y >= high - band
            small = median_height > 0 and item.height < median_height * SMALL_FONT_RATIO
            if at_edge and _PAGE_DASH_RE.match(text):
                patterns.add(text)
            if at_edge and small and len(text) <= EDGE_MAX_CHARS:
                seen.add(text)
        counter.update(seen)
    repeated = {text for text, count in counter.items() if count >= RUNNING_HEADER_MIN_PAGES}
    return patterns | repeated
