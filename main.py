import os

from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def greeting():
    return {"message": "Hello from the next release!"}


@app.get("/health")
def health():
    return {"status": "ok", "revision": os.getenv("APP_REVISION", "local")}
