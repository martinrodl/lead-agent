from fastapi import FastAPI, WebSocket, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_
import asyncio
import uuid
import json

from .models.lead import LeadIn, LeadOut, Lead
from .agents.scorer import analyze_lead_full
from .agents.enricher import enrich_company
from .database import get_db, engine, Base

# Create tables
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

app = FastAPI(title="Lead Qualifier Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    await init_db()

@app.websocket("/ws/leads")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    # Simple echo for now, or broadcast updates
    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_text(f"Message received: {data}")
    except:
        pass

@app.post("/leads/raw", response_model=LeadOut)
async def process_lead(lead: LeadIn, db: AsyncSession = Depends(get_db)):
    # Parallel processing
    # score_lead from prompt returned int, but we realized we need more info.
    # We use analyze_lead_full which returns the dict from IntentClassifier.

    analysis_task = asyncio.create_task(analyze_lead_full(lead))
    enrich_task = asyncio.create_task(enrich_company(lead.company or ""))

    analysis_result = await analysis_task
    company_data = await enrich_task

    # Generate ID if not present
    lead_id = lead.lead_id or f"lead_{uuid.uuid4()}"

    # Create DB entry
    db_lead = Lead(
        lead_id=lead_id,
        name=lead.name,
        email=lead.email,
        company_name=lead.company,
        message=lead.message,
        timestamp=lead.timestamp,
        source=lead.source,
        score=analysis_result.get("final_score", 0),
        summary=analysis_result.get("summary", ""),
        recommended_action=analysis_result.get("recommended_action", ""),
        company_data=company_data,
        intent_score=analysis_result.get("intent"),
        budget_score=analysis_result.get("budget"),
        urgency_score=analysis_result.get("urgency"),
        fit_score=analysis_result.get("fit"),
        category=analysis_result.get("category"),
        risks=analysis_result.get("risks"),
        status="new"
    )

    db.add(db_lead)
    await db.commit()
    await db.refresh(db_lead)

    return LeadOut(
        lead_id=lead_id,
        score=db_lead.score,
        summary=db_lead.summary,
        company=db_lead.company_data,
        recommended_action=db_lead.recommended_action,
        name=db_lead.name,
        email=db_lead.email,
        timestamp=db_lead.timestamp,
        message=db_lead.message
    )

@app.get("/leads")
async def get_leads(
    page: int = 1,
    limit: int = 10,
    search: str = "",
    score_min: int = 0,
    status: str = "all",
    db: AsyncSession = Depends(get_db)
):
    offset = (page - 1) * limit
    query = select(Lead).offset(offset).limit(limit)

    if search:
        query = query.where(
            or_(Lead.name.contains(search),
                Lead.email.contains(search),
                Lead.company_name.contains(search))
        )

    if score_min > 0:
        query = query.where(Lead.score >= score_min)

    if status != "all":
        query = query.where(Lead.status == status)

    result = await db.execute(query)
    leads = result.scalars().all()

    # Total count (simplified, ideally separate count query)
    # For MVP we can just return what we have or do a separate count if needed.
    # React Table expects total pages often.
    # I'll add a count query.
    # count_query = select(func.count()).select_from(Lead) ...
    # skipping count for speed/simplicity unless requested.

    return [l.to_dict() for l in leads]

# Additional endpoints (e.g. update status) could be added here.
