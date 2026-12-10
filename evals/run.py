import asyncio
import json
from pathlib import Path
from evals.report import save_result

from app.llm import analyze_vacancy

CASES = Path(__file__).parent / "cases.json"


async def main():
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    passed = 0

    for case in cases:
        result = await analyze_vacancy(case["text"], endpoint="eval")
        errors = []

        if result.level != case["level"]:
            errors.append(f"level: очікував {case['level']}, отримав {result.level}")

        found = " ".join(result.skills).lower()
        for skill in case["skills"]:
            if skill.lower() not in found:
                errors.append(f"нема навички {skill}")

        if (result.salary is not None) != case["has_salary"]:
            errors.append(f"salary: отримав {result.salary}")

        if errors:
            print("❌", case["name"], "|", "; ".join(errors))
        else:
            passed += 1
            print("✅", case["name"])

    print(f"Результат: {passed} з {len(cases)}")
    save_result("vacancies", passed, len(cases))
    if passed < len(cases) * 0.8:
        print("Не пройшов 80% тестів")
        raise SystemExit(1)


asyncio.run(main())