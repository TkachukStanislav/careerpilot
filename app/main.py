from fastapi import FastAPI

app = FastAPI(title="CareerPilot")


@app.get("/health")
async def health():
    return {"status": "ok"}