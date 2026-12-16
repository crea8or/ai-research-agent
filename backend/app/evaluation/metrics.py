def calculate_fact_coverage(
    response: str,
    expected_facts: list[str],
) -> float:

    if not expected_facts:
        return 0.0

    response_lower = response.lower()

    matched = sum(fact.lower() in response_lower for fact in expected_facts)

    return matched / len(expected_facts)
