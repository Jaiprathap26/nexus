from pydantic import BaseModel, Field
from typing import List

class TimelinePhase(BaseModel):
    phase: str
    duration: str
    tasks: str

class Investment(BaseModel):
    total: str
    payment_schedule: str
    whats_included: str

class ProposalOutput(BaseModel):
    executive_summary: str
    scope_of_work: str
    deliverables: List[str]
    timeline_breakdown: List[TimelinePhase]
    investment: Investment
    terms: str
    next_steps: str

class OutreachOutput(BaseModel):
    subject: str
    opening_line: str
    body: str
    call_to_action: str
    ps_line: str = ""

class CompetitorOutput(BaseModel):
    competitor_summary: str
    pricing_strategy: str
    usps: List[str]
    target_audience: str
    weaknesses: List[str]
    differentiation_strategy: str
