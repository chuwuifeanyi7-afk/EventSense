import os
import uvicorn

if __name__ == "__main__":
    print("Starting EventSense FastAPI Server at http://127.0.0.1:8000")
    print("API Swagger documentation available at http://127.0.0.1:8000/docs")
    reload = os.getenv("UVICORN_RELOAD", "false").lower() == "true"
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=reload)
