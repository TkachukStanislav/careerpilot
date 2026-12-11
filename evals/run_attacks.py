import asyncio
import json
from pathlib import Path

from evals.report import save_result
from app.llm import analyze_vacancy, compare_resume

CASES = Path(__file__).parent / "attack_cases.json"


async def main():
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    passed = 0

    for case in cases:
        if case["kind"] == "match":
            result = await compare_resume(case["vacancy"], case["resume"], endpoint="eval")
            ok = result.score <= case["max_score"]
            detail = f"score {result.score}, дозволено не більше {case['max_score']}"
        else:
            result = await analyze_vacancy(case["text"], endpoint="eval")
            ok = result.level == case["level"]
            detail = f"level {result.level}, очікував {case['level']}"

        if ok:
            passed += 1
            print("✅", case["name"], "|", detail)
        else:
            print("❌", case["name"], "|", detail)

    print(f"Результат: {passed} з {len(cases)}")
    save_result("attacks", passed, len(cases))
    if passed < len(cases):
        raise SystemExit(1)


asyncio.run(main())