from fastapi import FastAPI

app = FastAPI(title="DocuGo API")


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}
