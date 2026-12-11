"""构造样本生成：同一类别下不同 index 必须产生不同 PDF（防止克隆）。"""

from __future__ import annotations

from construct import _cross_page_table, _multi_column, _single_table, build_pdf


def test_single_table_samples_differ_by_index() -> None:
    first, _ = _single_table(1)
    second, _ = _single_table(2)

    assert build_pdf(first) != build_pdf(second)


def test_cross_page_samples_differ_by_index() -> None:
    first, _ = _cross_page_table(1)
    second, _ = _cross_page_table(2)

    assert build_pdf(first) != build_pdf(second)


def test_multi_column_samples_differ_by_index() -> None:
    first, _ = _multi_column(1)
    second, _ = _multi_column(2)

    assert build_pdf(first) != build_pdf(second)
