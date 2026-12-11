"""清单构造：同一 PDF 内容的构造样本只能入清单一次。"""

from __future__ import annotations

from pathlib import Path

from build_manifest import _dedupe_constructed


def test_dedupe_constructed_keeps_one_per_content(tmp_path: Path) -> None:
    same_a = tmp_path / "a.pdf"
    same_b = tmp_path / "b.pdf"
    different = tmp_path / "c.pdf"
    same_a.write_bytes(b"same-content")
    same_b.write_bytes(b"same-content")
    different.write_bytes(b"different-content")
    rows = [
        {"sample_id": "C-0001", "file": str(same_a)},
        {"sample_id": "C-0002", "file": str(same_b)},
        {"sample_id": "C-0003", "file": str(different)},
    ]

    unique = _dedupe_constructed(rows)

    assert [row["sample_id"] for row in unique] == ["C-0001", "C-0003"]
