"""页面边缘装饰识别测试（Phase 7.2）。"""

from __future__ import annotations

from dataagent.pipeline.merge.merger import MergedPage
from dataagent.pipeline.structure.edges import (
    is_furniture_pattern,
    page_furniture,
    pattern_lines,
    repeated_edge_items,
)
from dataagent.pipeline.structure.models import PageLayout
from dataagent.pipeline.table.geometry import PositionedText


def item(
    text: str, y: float, *, height: float = 10.7, x: float = 50.0, width: float = 300.0
) -> PositionedText:
    return PositionedText(text=text, x=x, y=y, width=width, height=height)


def layout(page_no: int, *items: PositionedText) -> PageLayout:
    return PageLayout(page_no=page_no, items=items)


def test_timestamp_url_and_page_ratio_are_furniture_patterns() -> None:
    assert is_furniture_pattern("2026/7/28 20:54")
    assert is_furniture_pattern("https://www.ccgp.gov.cn/zcfg/mof/200407/x.htm")
    assert is_furniture_pattern("5/8")


def test_dates_and_ranges_are_not_deterministic_furniture() -> None:
    # 页码形如 5-43 只在页面边缘剔除；正文里的日期不能按模式误删。
    assert not is_furniture_pattern("2024-05-29")
    assert not is_furniture_pattern("2024/5/29")
    assert not is_furniture_pattern("1-59")
    # `n/m` 只认纯页码，避免把条文引用当页脚。
    assert not is_furniture_pattern("第5/8条")


def test_repeated_small_edge_item_is_furniture() -> None:
    layouts = {
        page: layout(
            page,
            item("网页页眉标题", 810, height=8),
            item("正文第一行", 700),
            item("正文第二行", 680),
            item("正文第三行", 660),
        )
        for page in (1, 2, 3)
    }

    furniture = repeated_edge_items(layouts)

    assert "网页页眉标题" in furniture
    assert "正文第一行" not in furniture


def test_body_font_edge_item_is_not_furniture() -> None:
    layouts = {
        page: layout(
            page,
            item("边缘正文标题", 810, height=10.7),
            item("正文第一行", 700),
            item("正文第二行", 680),
            item("正文第三行", 660),
        )
        for page in (1, 2, 3)
    }

    assert "边缘正文标题" not in repeated_edge_items(layouts)


def test_edge_page_number_is_furniture() -> None:
    layouts = {
        page: layout(
            page,
            item("5-43", 810, height=10.7),
            item("正文第一行", 700),
            item("正文第二行", 680),
            item("正文第三行", 660),
        )
        for page in (1, 2, 3)
    }

    assert "5-43" in repeated_edge_items(layouts)


def test_page_number_in_page_middle_is_not_furniture() -> None:
    layouts = {
        page: layout(
            page,
            item("正文顶部", 700),
            item("正文中上", 660),
            item("正文中", 620),
            item("1-59", 500),
            item("正文下部", 400),
            item("正文底部", 300),
            item("正文最底", 250),
        )
        for page in (1, 2, 3)
    }

    assert "1-59" not in repeated_edge_items(layouts)


def test_markdown_pattern_lines_are_furniture() -> None:
    pages = (
        MergedPage(page_no=1, markdown="2026/7/28 20:54\n\n正文内容\n"),
        MergedPage(page_no=2, markdown="https://example.com/page\n正文内容\n"),
    )

    patterns = pattern_lines(pages)

    assert any(text.startswith("2026") for text in patterns)
    assert "https://example.com/page" in patterns
    assert "正文内容" not in patterns


def test_page_furniture_combines_signals() -> None:
    pages = (
        MergedPage(page_no=1, markdown="<u>重复页眉</u>\n\n正文\n"),
        MergedPage(page_no=2, markdown="<u>重复页眉</u>\n\n正文\n"),
        MergedPage(page_no=3, markdown="<u>重复页眉</u>\n\n正文\n"),
    )
    layouts = {page: PageLayout(page_no=page) for page in (1, 2, 3)}

    assert "重复页眉" in page_furniture(pages, layouts)
