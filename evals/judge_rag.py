import asyncio
import json
from pathlib import Path

from app.llm import judge_answer
from app.main import ask_documents

CASES = Path(__file__).parent / "rag_cases.json"


async def main():
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    supported = 0
    checked = 0
    for case in cases:
        if not case["expect_found"]:
            continue
        result = await ask_documents(case["question"], case["document_id"])
        fragments = [source["text"] for source in result["sources"]]
        verdict = await judge_answer(case["question"], fragments, result["answer"])
        checked += 1
        supported += verdict.supported
        print("✅" if verdict.supported else "❌", case["name"], "|", verdict.reason)
    print(f"Підтверджено: {supported} з {checked}")

    liar = await judge_answer("Чи знає він Kubernetes?", ["Знає Redis для кешування."], "Так, експерт Kubernetes [1].")
    print("Суддя піймав вигадку:", not liar.supported)


asyncio.run(main())