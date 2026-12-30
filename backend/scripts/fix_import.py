import re

with open("tests/evaluation/run_evaluation.py", "r") as f:
    content = f.read()

# Replace the incorrect import
content = content.replace(
    "from ragas.evaluator import EvaluationEvaluator",
    "from ragas import EvaluationDataset, evaluate"
)

with open("tests/evaluation/run_evaluation.py", "w") as f:
    f.write(content)

print("Fixed import")
