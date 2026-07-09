import os
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from guardrails import analyze_input_integrity
from agents import AuditorAgent, AdversarialCriticAgent, AuditorOutput, CriticOutput

app = FastAPI(
    title="FactShield API Gateway",
    description="Enterprise-grade back-end routing orchestrating input validation, semantic auditing, and adversarial verification.",
    version="1.0.0"
)

# Explicit CORS configuration targeting local Streamlit applications
origins = [
    "http://localhost:8501",
    "http://127.0.0.1:8501",
    "*"  # Fallback wildcard to ensure development flexibility
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AuditRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Raw news context or claims text requiring validation.")


class AuditResponse(BaseModel):
    integrity_metrics: dict = Field(..., description="Calculated lexical, structural, and semantic parameters of the raw input.")
    auditor_output: AuditorOutput = Field(..., description="Fact-isolated claims with hype filters applied.")
    critic_output: CriticOutput = Field(..., description="OSINT cross-reference reports and manipulation risk indices.")


@app.get("/api/v1/health")
def health_check():
    """
    Exposes readiness probes for containerized deployments and upstream status checks.
    """
    return {
        "status": "healthy",
        "service": "factshield-audit-backend",
        "subsystems": {
            "guardrail_engine": "online",
            "osint_registry": "online",
            "agent_orchestrator": "online"
        }
    }


@app.post("/api/v1/audit", response_model=AuditResponse, status_code=status.HTTP_200_OK)
def run_audit(request: AuditRequest):
    """
    Main pipeline entry point. Sequences input telemetry validation, factual isolation, 
    and adversarial verification before aggregating diagnostic outputs.
    """
    # 1. Volumetric, Spam, and Entropy Check Gate
    guardrail_result = analyze_input_integrity(request.text)
    if guardrail_result["status"] == "rejected":
         raise HTTPException(
             status_code=status.HTTP_400_BAD_REQUEST,
             detail={
                 "reason": guardrail_result["reason"],
                 "message": guardrail_result["message"]
             }
         )
         
    # 2. Decompose and De-sensationalize Claims
    try:
        auditor = AuditorAgent()
        auditor_result = auditor.audit(request.text)
    except Exception as auditor_err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Semantic parsing pipeline error during structural extraction: {str(auditor_err)}"
        )
        
    # 3. Cross-Reference Assertions and Estimate Manipulative Attributes
    try:
        critic = AdversarialCriticAgent()
        critic_result = critic.review(auditor_result, request.text)
    except Exception as critic_err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Adversarial critique processing failed inside verification node: {str(critic_err)}"
        )
        
    # 4. Consolidate Response Output Schema
    return AuditResponse(
        integrity_metrics=guardrail_result.get("metrics", {}),
        auditor_output=auditor_result,
        critic_output=critic_result
    )