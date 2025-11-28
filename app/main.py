from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.routers import agent, chat, model, template
from app.utils.exceptions import ModelNotFoundError, TemplateNotFoundError

app = FastAPI(title="Ollama API Server", version="1.0.0")


@app.exception_handler(ModelNotFoundError)
async def model_not_found_handler(request: Request, exc: ModelNotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(TemplateNotFoundError)
async def template_not_found_handler(request: Request, exc: TemplateNotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


app.include_router(chat.router)
app.include_router(agent.router)
app.include_router(model.router)
app.include_router(template.router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, workers=8)
