"""Local HTTP adapter for the public CARL contracts."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .__main__ import SimulationRequest, simulate
from .adapters import preprocess
from .contracts import PostResult, PreRequest, PreResult
from .fit_audit import FitAuditRequest, FitAuditResult, audit_fit
from .policy import PolicyCheck, PolicyDecision, evaluate_tool

app = FastAPI(title="CARL", version="1.0")


@app.exception_handler(RequestValidationError)
async def invalid_request(_request: Request, _error: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": "Invalid CARL request"})


app.post("/v1/preprocess", response_model=PreResult)(preprocess)
app.post("/v1/validate", response_model=PostResult)(simulate)
app.post("/v1/audit-fit", response_model=FitAuditResult)(audit_fit)
app.post("/v1/policy/evaluate", response_model=PolicyDecision)(evaluate_tool)
