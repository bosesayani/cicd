
from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def greeting():
    return {"message": "Hello from cicd!"}


@app.get("/health")
def health():
    return {"status": "ok"}
