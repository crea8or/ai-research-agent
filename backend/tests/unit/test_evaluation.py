import pytest

from app.evaluation.metrics import calculate_fact_coverage
from app.evaluation.report import generate_report


@pytest.mark.unit
def test_fact_coverage():

    response = "Python was created by Guido van Rossum."

    facts = [
        "Python",
        "Guido van Rossum",
    ]

    assert calculate_fact_coverage(response, facts) == 1.0


@pytest.mark.unit
def test_partial_fact_coverage():

    response = "Python is a programming language."

    facts = [
        "Python",
        "Guido van Rossum",
    ]

    assert calculate_fact_coverage(response, facts) == 0.5


@pytest.mark.unit
def test_empty_expected_facts():

    assert calculate_fact_coverage("Anything", []) == 0.0


@pytest.mark.unit
def test_evaluation_report():

    results = [
        {
            "fact_coverage": 1.0,
            "judge": {
                "correctness": 5,
                "relevance": 4,
                "completeness": 4,
            },
        },
        {
            "fact_coverage": 0.5,
            "judge": {
                "correctness": 3,
                "relevance": 4,
                "completeness": 2,
            },
        },
    ]

    report = generate_report(results)

    assert report["total_cases"] == 2
    assert report["average_fact_coverage"] == 0.75
    assert report["average_correctness"] == 4.0
