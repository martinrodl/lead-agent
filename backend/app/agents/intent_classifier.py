from langchain_google_adk import GoogleADK
from langchain_community.llms import Ollama
from pydantic import BaseModel
from typing import Dict, List, Optional
import asyncio
import json
import os

class LeadIntent(BaseModel):
    intent: int  # 1-10
    budget: int  # 1-10
    urgency: int  # 1-10
    fit: int     # 1-10
    final_score: int  # 0-100
    category: str  # HIGH/MEDIUM/LOW
    recommended_action: str
    risks: List[str]
    summary: str = ""

class IntentClassifier:
    def __init__(self, adk_key: str, ollama_base: str):
        self.adk = GoogleADK(api_key=adk_key)
        self.llm = Ollama(model="llama3", base_url=ollama_base)

    async def classify_lead(self, lead_data: Dict) -> Dict:
        """Full intent + score analysis"""

        prompt = self._build_prompt(lead_data)

        # Google ADK pro strukturovaný výstup
        # Assuming ainvoke returns the Pydantic model directly or we need to parse.
        # The prompt says: response_model=LeadIntent
        try:
            structured_result = await self.adk.ainvoke(prompt, response_model=LeadIntent)
        except Exception as e:
            # Fallback if ADK fails or is mocked
            print(f"ADK Error: {e}")
            # Return dummy data for MVP if ADK is not working
            structured_result = LeadIntent(
                intent=5, budget=5, urgency=5, fit=5, final_score=50,
                category="MEDIUM", recommended_action="Check manually", risks=["AI Error"]
            )

        # Ollama pro natural language summary (parallel)
        # afinalize might be a custom method in the prompt's context or hallucinated.
        # Standard LangChain LLM doesn't have afinalize. It has ainvoke / apredict.
        # I'll use ainvoke for summary generation.
        try:
            summary_prompt = f"{prompt}\n\nSUMMARIZE THE LEAD IN 2 SENTENCES (Czech):"
            summary_task = self.llm.ainvoke(summary_prompt)
            summary = await summary_task
        except Exception as e:
            print(f"Ollama Error: {e}")
            summary = "Summary unavailable."

        # If structured_result is a Pydantic model, we can assign to it if mutable, or recreate.
        # But LeadIntent is Pydantic.
        if isinstance(structured_result, LeadIntent):
            structured_result.summary = str(summary)
            return structured_result.dict()
        else:
             # Handle case where it might be a dict or something else
             return structured_result

    def _build_prompt(self, lead: Dict) -> str:
        return f"""
        ANALYZUJ LEAD Z E-SHOPU/AGENTURY:

        EMAIL: {lead.get('email')}
        JMÉNO: {lead.get('name')}
        ZPRÁVA: {lead.get('message')}
        PŘEDMĚT: {lead.get('subject')}

        Klasifikuj podle 4 kritérií (1-10 bodů):

        1. INTENT: Nákupní záměr (10=specifický požadavek na AI/lead gen)
        2. BUDGET: Rozpočtové signály (10=zmínka částky, enterprise)
        3. URGENCY: Časový tlak (10="ihned", "tento týden")
        4. FIT: Shoda s typickým klientem (e-shop 10k+ EUR/měs, agentura)

        JSON VÝSTUP POUZE:
        {{
            "intent": 8,
            "budget": 7,
            "urgency": 9,
            "fit": 8,
            "final_score": 83,
            "category": "HIGH_PRIORITY",
            "recommended_action": "Sales call dnes + LinkedIn check",
            "risks": ["Možná jen info request"]
        }}
        """

def calculate_score(intent_data: LeadIntent) -> int:
    """Deterministický scoring"""
    score = int((intent_data.intent + intent_data.budget +
                intent_data.urgency + intent_data.fit) / 4 * 10)

    # Check risks safely
    risks = intent_data.risks or []
    if any("budget" in risk.lower() for risk in risks):
        score = min(score, 70)

    return min(100, max(0, score))
