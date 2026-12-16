import asyncio
import json
from pathlib import Path

from app.evaluation.judge import evaluate_response
from app.evaluation.metrics import calculate_fact_coverage
from app.evaluation.report import generate_report
from app.services.llm_service import generate_response

DATASET = (
    Path(__file__).resolve().parents[2] / "evaluations" / "datasets" / "general_qa.json"
)


async def run_evaluation():

    dataset = json.loads(DATASET.read_text(encoding="utf-8"))

    results = []

    for item in dataset:
        generated = await generate_response(
            [
                {
                    "role": "user",
                    "content": item["question"],
                }
            ]
        )

        answer = generated.content

        judge_result = await evaluate_response(
            question=item["question"],
            reference_answer=item["reference_answer"],
            generated_answer=answer,
        )

        fact_coverage = calculate_fact_coverage(
            answer,
            item["expected_facts"],
        )

        results.append(
            {
                "id": item["id"],
                "answer": answer,
                "fact_coverage": fact_coverage,
                "judge": judge_result,
            }
        )

    return results


async def main():
    results = await run_evaluation()

    report = generate_report(results)

    print(json.dumps(report, indent=2))

    with open("evaluation-report.json", "w", encoding="utf-8") as file:
        json.dump(
            {"report": report, "results": results},
            file,
            indent=2,
            ensure_ascii=False,
        )


if __name__ == "__main__":
    asyncio.run(main())
