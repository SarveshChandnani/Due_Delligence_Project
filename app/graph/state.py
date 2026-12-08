# app/graph/state.py
from typing import TypedDict, Annotated, List, Dict, Optional
from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages
from enum import StrEnum


# class AgentState(TypedDict):
#     """Main state for our Due Diligence Agent"""
#     messages: Annotated[List[BaseMessage], add_messages]
#     session_id: str
#     company_name: str
    
#     # Due Diligence Specific Fields
#     plan: Optional[List[str]]                    # Due diligence steps
#     retrieved_context: Optional[str]
#     analysis_per_section: Optional[Dict[str, str]]  # Team, Market, Traction, etc.
#     risks: Optional[List[str]]
#     opportunities: Optional[List[str]]
#     overall_score: Optional[float]
#     final_memo: Optional[str]
#     sources: List[Dict]
#     next: str

class Intent(StrEnum):
    RAG = "rag_question"
    REPORT = "dda_report"

def merge_dicts(a, b): return {**(a or {}), **(b or {})}

class AgentState(TypedDict):
    """State for Due Diligence Agent"""
    messages: Annotated[List[BaseMessage], add_messages]
    intent: Intent
    
    session_id: str
    company_name: str
    
    # Due Diligence Sections
    team_assessment: Optional[str]
    market_analysis: Optional[str]
    financial_analysis: Optional[str]
    legal_ip_review: Optional[str]
    product_tech_risks: Optional[str]

    errors: Annotated[dict, merge_dicts]
    report_status: str                        
    missing_sections: list[str]
    
    final_report: Optional[str]
    sources: List[Dict]
    next: str




