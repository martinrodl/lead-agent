import os
from .intent_classifier import IntentClassifier, calculate_score, LeadIntent
from ..models.lead import LeadIn

# Helper function exposed to main.py
async def score_lead(lead: LeadIn) -> int:
    adk_key = os.getenv("GOOGLE_ADK_KEY", "dummy_key")
    ollama_base = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")

    classifier = IntentClassifier(adk_key, ollama_base)

    # Convert Pydantic LeadIn to dict for classifier
    lead_dict = lead.dict()

    # Classify
    result_dict = await classifier.classify_lead(lead_dict)

    # Calculate deterministic score based on result
    # We need to convert dict back to LeadIntent or just use dict values if calculate_score supports it.
    # But calculate_score expects LeadIntent.
    lead_intent = LeadIntent(**result_dict)

    # Note: classify_lead already calculates final_score in JSON, but we might want to recalculate or verify.
    # The prompt's calculate_score function logic seems to be post-processing.
    final_score = calculate_score(lead_intent)

    # We might want to return more than just int, but main.py expects int from score_lead
    # and then calls generate_summary.
    # However, classify_lead returns summary too.
    # We might need to adjust main.py to use the full result.
    # For now, return score. But we lose the summary and other fields if we only return int.
    # I'll modify main.py to handle this better, or I'll attach the result to the lead object?
    # No, main.py calls `summary = await generate_summary(...)`.

    return final_score

async def analyze_lead_full(lead: LeadIn) -> dict:
    """Returns full analysis including score, summary, etc."""
    adk_key = os.getenv("GOOGLE_ADK_KEY", "dummy_key")
    ollama_base = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
    classifier = IntentClassifier(adk_key, ollama_base)
    return await classifier.classify_lead(lead.dict())
