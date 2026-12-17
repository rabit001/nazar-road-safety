from fastapi import FastAPI

app = FastAPI(
    title="NAZAR AI Engine",
    description="AI-powered road safety and near-miss detection system",
    version="0.1.0"
)


@app.get("/")
def home():
    return {
        "project": "NAZAR",
        "status": "running",
        "version": "0.1.0"
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "service": "nazar-ai-engine"
    }