from pathlib import Path
from types import MappingProxyType

import pandas as pd
import pytest
from gbd_foodservice_insights.analysis import AnalysisRequest, CachedCategorization, MonthlyCounts
from gbd_foodservice_insights.testing import a_request, input_csv_text


@pytest.fixture
def golden_request(tmp_path: Path) -> AnalysisRequest:
    """The most complete report the tests can build offline: every product is in the cache, and
    the headcounts reach the procurement pages."""
    baseline = pd.read_csv(Path(__file__).parent / "data" / "aggregated_baseline.csv")
    baseline = baseline[baseline["category"].notna() & (baseline["category"] != "No Matches Found")]
    cached = baseline.drop_duplicates("product")
    request = a_request(
        tmp_path,
        counts=MonthlyCounts(
            "people", MappingProxyType({"2023-10": 900, "2023-11": 1000, "2023-12": 1100})
        ),
        categorization_cache=tuple(
            CachedCategorization(product, category, product.lower())
            for product, category in zip(cached["product"], cached["category"], strict=True)
        ),
    )
    request.input_csv.write_text(
        input_csv_text(baseline[["product", "date", "kilos_total"]].itertuples(index=False))
    )
    return request
