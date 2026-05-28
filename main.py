import asyncio
import uuid
import logging
from typing import Dict, Any
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ValidationError

from agents.proposal_agent import generate_proposal
from agents.outreach_agent import generate_outreach_email, format_email_for_display
from agents.competitor_agent import run_competitor_spy
from utils.logger import get_logger

logger = get_logger(__name__)

# ─────────────────────────────────────────────
# APP SETUP
# ─────────────────────────────────────────────

app = FastAPI(
    title="NEXUS AI API",
    description="Production-ready AI tools for freelancers",
    version="1.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

# ─────────────────────────────────────────────
# IN-MEMORY JOB QUEUE
# ─────────────────────────────────────────────
# For production, this would be Redis/Celery.
jobs_store: Dict[str, Any] = {}

# ─────────────────────────────────────────────
# REQUEST MODELS
# ─────────────────────────────────────────────

class ProposalRequest(BaseModel):
    client_name: str
    project_type: str
    budget: str
    timeline: str
    special_requirements: str = ""

class OutreachRequest(BaseModel):
    name: str
    company: str
    industry: str
    pain_point: str

class CompetitorRequest(BaseModel):
    competitor_url: str
    your_service: str


# ─────────────────────────────────────────────
# GLOBAL EXCEPTION HANDLERS
# ─────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"success": False, "error": "Internal server error. Please try again later."}
    )

@app.exception_handler(ValidationError)
async def validation_exception_handler(request: Request, exc: ValidationError):
    logger.warning(f"Validation error: {exc}")
    return JSONResponse(
        status_code=422,
        content={"success": False, "error": "Invalid request parameters.", "details": exc.errors()}
    )


# ─────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────

@app.get("/")
async def serve_dashboard():
    return FileResponse("static/index.html")

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "NEXUS AI", "version": "1.1.0"}

@app.get("/api/jobs/{job_id}")
async def get_job_status(job_id: str):
    if job_id not in jobs_store:
        raise HTTPException(status_code=404, detail="Job not found")
    return jobs_store[job_id]


@app.post("/api/proposal")
async def create_proposal(request: ProposalRequest, bg_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    jobs_store[job_id] = {"status": "pending", "type": "proposal"}

    def run_task():
        try:
            logger.info(f"Starting proposal job {job_id}")
            proposal = generate_proposal(
                client_name=request.client_name,
                project_type=request.project_type,
                budget=request.budget,
                timeline=request.timeline,
                special_requirements=request.special_requirements
            )
            jobs_store[job_id] = {"status": "completed", "data": proposal.model_dump()}
        except Exception as e:
            logger.error(f"Job {job_id} failed: {e}")
            jobs_store[job_id] = {"status": "failed", "error": f"Proposal generation failed: {str(e)}"}

    bg_tasks.add_task(run_task)
    return {"success": True, "job_id": job_id, "message": "Proposal generation started."}


@app.post("/api/outreach")
async def create_outreach_email(request: OutreachRequest):
    # Outreach is fast enough to run synchronously, but we wrap in robust try-except
    try:
        email_data = generate_outreach_email(
            name=request.name,
            company=request.company,
            industry=request.industry,
            pain_point=request.pain_point
        )
        formatted = format_email_for_display(email_data, request.name)

        return {
            "success": True,
            "data": {
                "structured": email_data.model_dump(),
                "formatted_text": formatted
            }
        }
    except ValueError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to generate outreach email due to an internal error.")


@app.post("/api/competitor")
async def analyze_competitor(request: CompetitorRequest, bg_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    jobs_store[job_id] = {"status": "pending", "type": "competitor"}

    async def run_task():
        try:
            logger.info(f"Starting competitor job {job_id}")
            report = await run_competitor_spy(
                competitor_url=request.competitor_url,
                your_service=request.your_service
            )
            jobs_store[job_id] = {"status": "completed", "data": report}
        except ValueError as e:
            logger.error(f"Job {job_id} failed with validation/scraping error: {e}")
            jobs_store[job_id] = {"status": "failed", "error": str(e)}
        except Exception as e:
            logger.error(f"Job {job_id} failed: {e}")
            jobs_store[job_id] = {"status": "failed", "error": "Competitor analysis failed due to an internal error."}

    bg_tasks.add_task(run_task)
    return {"success": True, "job_id": job_id, "message": "Competitor analysis started."}
