"""Every page of the customer's PDF as a PNG in `__screenshots__/`, which doubles as a gallery of
the report and shows a reviewer each changed page as an image diff.

Pages are rasterized from their matplotlib figures with Agg, not from the PDF: that needs no PDF
renderer, and matplotlib already tests its own PDF backend. Agg's pixels differ by platform, so
this runs only in the image this directory's `Dockerfile` builds, through `just test-screenshots`.

Concurrency: other sessions may run this test in the same checkout at the same time. So the
actual pages go to this test's own `tmp_path`, a failure's images go to a fresh directory under
`test-results/pdf-screenshots/`, and `UPDATE_SCREENSHOTS=1` replaces each PNG atomically and only
when its pixels changed.
"""

import os
import re
import shutil
import subprocess
import tempfile
import time
import unicodedata
import uuid
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from gbd_foodservice_insights.analysis import AnalysisRequest, analyze
from gbd_foodservice_insights.report.pdf import report as report_module
from gbd_foodservice_insights.report.pdf import text_pages
from gbd_foodservice_insights.testing import KeywordLlmClient
from matplotlib.figure import Figure
from matplotlib.testing.compare import compare_images
from matplotlib.testing.exceptions import ImageComparisonFailure

REPO_ROOT = Path(__file__).parents[5]
SCREENSHOTS_DIR = Path(__file__).parent / "__screenshots__"
RESULTS_DIR = Path(__file__).parents[3] / "test-results" / "pdf-screenshots"
# A letter page at 850×1100.
DPI = 100

pytestmark = pytest.mark.skipif(
    not os.environ.get("PDF_SCREENSHOTS_CONTAINER"),
    reason="renders only in the pinned container: run `just test-screenshots`",
)


def _page_title(figure: Figure) -> str:
    """A chart's suptitle or first axes title, or else a text page's first line."""
    titles = [figure.get_suptitle(), *(ax.get_title() for ax in figure.axes)]
    texts = [text.get_text() for ax in figure.axes for text in ax.texts]
    return next(title for title in [*titles, *texts] if title.strip())


def _slug(title: str) -> str:
    # NFKD turns the subscript in "CO₂e" into a plain 2.
    ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")


class _ScreenshotPdf:
    """Stands in for ``PdfPages``, saving each page as a PNG named for its title, so inserting a
    page adds one file rather than renaming every page after it."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.names: list[str] = []

    def savefig(self, figure: Figure, /) -> None:
        # The cover's first line is the customer's report name.
        slug = _slug(_page_title(figure)) if self.names else "title"
        name = slug
        suffix = 2
        while name in self.names:
            name = f"{slug}-{suffix}"
            suffix += 1
        self.names.append(name)
        # Rendered now: the page number is removed from the figure once this returns.
        figure.savefig(self.directory / f"{name}.png", dpi=DPI, metadata={"Software": None})


def _problems(actual_dir: Path) -> dict[str, str]:
    """Each PNG filename that differs between ``actual_dir`` and the screenshots, and why."""
    actual = {path.name for path in actual_dir.glob("*.png")}
    expected = {path.name for path in SCREENSHOTS_DIR.glob("*.png")}
    problems = {name: "no page renders it any more" for name in expected - actual}
    problems |= {name: "a new page" for name in actual - expected}
    for name in actual & expected:
        try:
            result = compare_images(
                str(SCREENSHOTS_DIR / name), str(actual_dir / name), tol=0, in_decorator=True
            )
        except ImageComparisonFailure as error:
            problems[name] = str(error)
            continue
        if result is not None:
            problems[name] = f"pixels differ, RMS {result['rms']:.3f}"
    return dict(sorted(problems.items()))


def _replace_atomically(source: Path, target: Path) -> None:
    """So a run comparing against ``target`` meanwhile never reads half a file."""
    staging = target.with_name(f".{target.name}.{uuid.uuid4().hex}.tmp")
    shutil.copyfile(source, staging)
    staging.replace(target)


def _update_screenshots(actual_dir: Path, problems: dict[str, str]) -> None:
    changed = [actual_dir / name for name in problems if (actual_dir / name).exists()]
    stale = [SCREENSHOTS_DIR / name for name in problems if not (actual_dir / name).exists()]
    if changed:
        subprocess.run(["oxipng", "--opt", "max", "--strip", "safe", *changed], check=True)
    SCREENSHOTS_DIR.mkdir(exist_ok=True)
    for actual in changed:
        _replace_atomically(actual, SCREENSHOTS_DIR / actual.name)
    for path in stale:
        path.unlink(missing_ok=True)


def _save_results(actual_dir: Path, problems: dict[str, str]) -> Path:
    """Copy each problem page's actual, expected and diff images to a directory of this run's
    own, which CI uploads."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%d-%H%M%S-"), dir=RESULTS_DIR))
    for name in problems:
        stem = Path(name).stem
        for source, kind in (
            (actual_dir / name, "actual"),
            (SCREENSHOTS_DIR / name, "expected"),
            (actual_dir / f"{stem}-failed-diff.png", "diff"),
        ):
            if source.exists():
                shutil.copyfile(source, run_dir / f"{stem}-{kind}.png")
    return run_dir


def test_every_pdf_page_matches_its_screenshot(
    golden_request: AnalysisRequest, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    actual_dir = tmp_path / "screenshots"
    actual_dir.mkdir()
    monkeypatch.setattr(
        report_module, "PdfPages", lambda _path: nullcontext(_ScreenshotPdf(actual_dir))
    )
    monkeypatch.setattr(text_pages, "datetime", SimpleNamespace(now=lambda: datetime(2026, 1, 15)))

    analyze(golden_request, llm=KeywordLlmClient())

    problems = _problems(actual_dir)
    if os.environ.get("UPDATE_SCREENSHOTS"):
        _update_screenshots(actual_dir, problems)
        return
    if problems:
        run_dir = _save_results(actual_dir, problems)
        listing = "\n".join(f"  {name}: {problem}" for name, problem in problems.items())
        pytest.fail(
            f"PDF pages differ from {SCREENSHOTS_DIR.relative_to(REPO_ROOT)}:\n{listing}\n"
            f"Actual, expected and diff images are in {run_dir.relative_to(REPO_ROOT)}.\n"
            "If the change was intended, run `just screenshots-update`, open each changed PNG, "
            "and describe what changed in the PR.",
            pytrace=False,
        )
