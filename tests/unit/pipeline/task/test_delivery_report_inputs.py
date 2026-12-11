"""报送输入聚合：扫描页（需 OCR）不计入识别失败（Phase 7.3）。"""

from dataagent.contracts.errors import DefectCode
from dataagent.pipeline.repair.gap import PageGap
from dataagent.pipeline.task.delivery import _failure_counts


def test_scan_gap_is_excluded_from_failure_counts() -> None:
    gaps = {
        1: PageGap(
            doc_id="d",
            page_no=1,
            defect_codes=(DefectCode.ENCODING_LOSS, DefectCode.LOW_DENSITY),
            evidence=("needs_ocr",),
        ),
        2: PageGap(
            doc_id="d",
            page_no=2,
            defect_codes=(DefectCode.LOW_DENSITY,),
        ),
    }

    assert _failure_counts(gaps) == ((DefectCode.LOW_DENSITY, 1),)


def test_gap_codes_are_deduplicated_per_page() -> None:
    gaps = {
        1: PageGap(
            doc_id="d",
            page_no=1,
            defect_codes=(DefectCode.LOW_DENSITY, DefectCode.LOW_DENSITY),
        ),
    }

    assert _failure_counts(gaps) == ((DefectCode.LOW_DENSITY, 1),)
