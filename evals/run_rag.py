import asyncio
import json
from pathlib import Path
from evals.report import save_result

from app.main import ask_documents

CASES = Path(__file__).parent / "rag_cases.json"


async def main():
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    passed = 0
    for case in cases:
        result = await ask_documents(case["question"], case["document_id"])
        found = bool(result["sources"])
        if found == case["expect_found"]:
            passed += 1
            print("✅", case["name"])
        else:
            print("❌", case["name"], "|", result["answer"])
    print(f"Результат: {passed} з {len(cases)}")
    save_result("rag", passed, len(cases))

asyncio.run(main())