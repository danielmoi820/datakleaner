# api.py
from fastapi import FastAPI
from pydantic import BaseModel
from backend.main import run_action

app = FastAPI(title="App API")


class ActionRequest(BaseModel):
    user_email: str
    text: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/action")
def perform_action(req: ActionRequest):
    return run_action(req.user_email, req.text)
