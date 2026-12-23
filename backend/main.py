import os
import time
import uuid
from fastapi import FastAPI, HTTPException, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from agents import AdversarialCriticAgent, AuditorAgent, AuditorOutput, CriticOutput
from guardrails import analyze_input_integrity

app = FastAPI(title="FactShield API Gateway", version="2.0.0")

raw_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:8501,http://127.0.0.1:8501")
origins = [o.strip() for o in raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials="*" not in origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AuditRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Raw news text or claims to audit.")


class AuditResponse(BaseModel):
    request_id: str
    processing_ms: int
    integrity_metrics: dict
    auditor_output: AuditorOutput
    critic_output: CriticOutput


@app.get("/api/v1/health")
def health_check():
    return {
        "status": "healthy",
        "service": "factshield-audit-backend",
        "subsystems": {
            "guardrail_engine": "online",
            "osint_engine": "online (local + wikipedia)",
            "agent_orchestrator": "online",
        },
    }


@app.post("/api/v1/audit", response_model=AuditResponse, status_code=status.HTTP_200_OK)
def run_audit(request: AuditRequest, response: Response):
    start = time.perf_counter()
    req_id = uuid.uuid4().hex[:8]
    response.headers["X-Request-ID"] = req_id

    guardrail = analyze_input_integrity(request.text)
    if guardrail["status"] == "rejected":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"reason": guardrail["reason"], "message": guardrail["message"]},
        )

    try:
        auditor_result = AuditorAgent().audit(request.text)
        critic_result = AdversarialCriticAgent().review(auditor_result, request.text)
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Audit pipeline error ({req_id}): {err}",
        )

    return AuditResponse(
        request_id=req_id,
        processing_ms=int((time.perf_counter() - start) * 1000),
        integrity_metrics=guardrail["metrics"],
        auditor_output=auditor_result,
        critic_output=critic_result,
    )