from uuid import uuid4

import structlog
from fastapi import FastAPI, Request, Response
from starlette.middleware.base import RequestResponseEndpoint

from requity.contracts import ResearchRequest, ResearchReport
from requity.observability import configure_logging
from requity.settings import Settings
from requity.graph import run_research, ResearchInput

settings = Settings()
configure_logging(settings.log_level)

logger = structlog.get_logger()

app = FastAPI(title=settings.app_name)


# middleware
@app.middleware("http")
async def add_run_id(
    request: Request,
    call_next: RequestResponseEndpoint,
) -> Response:
    run_id = str(uuid4())

    structlog.contextvars.bind_contextvars(run_id=run_id)

    try:
        response = await call_next(request)

        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
        )
        response.headers["X-Run-ID"] = run_id
        return response
    finally:
        structlog.contextvars.clear_contextvars()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/research", response_model=ResearchReport)
def research(request: ResearchRequest) -> ResearchReport:
    return run_research(request)
