def generate_report(results: list[dict]) -> dict:

    if not results:
        return {"total_cases": 0}

    total = len(results)

    return {
        "total_cases": total,
        "average_fact_coverage": round(
            sum(r["fact_coverage"] for r in results) / total,
            2,
        ),
        "average_correctness": round(
            sum(r["judge"]["correctness"] for r in results) / total,
            2,
        ),
        "average_relevance": round(
            sum(r["judge"]["relevance"] for r in results) / total,
            2,
        ),
        "average_completeness": round(
            sum(r["judge"]["completeness"] for r in results) / total,
            2,
        ),
    }
