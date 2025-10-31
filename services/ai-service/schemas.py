"""
Pydantic schemas for AI service
"""
from typing import Dict, List, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field
import uuid


# Document Analysis
class DocumentAnalysisRequest(BaseModel):
    """Request for document analysis"""
    document_id: str
    document_type: str
    document_text: str
    case_context: Optional[Dict[str, Any]] = {}
    force_refresh: bool = False


class DocumentAnalysisResponse(BaseModel):
    """Response from document analysis"""
    document_id: str
    analysis: Dict[str, Any]
    confidence_score: float = Field(ge=0.0, le=1.0)
    processing_time_ms: int
    model_version: str
    tokens_used: int


# Case Recommendations
class CaseRecommendationRequest(BaseModel):
    """Request for case recommendations"""
    case_id: str
    case_type: str
    case_status: str
    incident_date: str
    case_summary: str
    available_evidence: List[str] = []
    challenges: Optional[List[str]] = []
    case_documents: Optional[List[Dict[str, Any]]] = []
    force_refresh: bool = False


class CaseRecommendationResponse(BaseModel):
    """Response with case recommendations"""
    case_id: str
    recommendations: Dict[str, Any]
    confidence_score: float = Field(ge=0.0, le=1.0)
    generated_at: Optional[str] = None
    model_version: str
    tokens_used: int


# Case Law Research
class CaseLawResearchRequest(BaseModel):
    """Request for case law research"""
    query: str
    jurisdiction: str = "Georgia"
    case_type: Optional[str] = None
    specific_issues: Optional[List[str]] = []
    case_context: Optional[Dict[str, Any]] = {}


class CaseLawResearchResponse(BaseModel):
    """Response from case law research"""
    query: str
    jurisdiction: str
    research_results: Dict[str, Any]
    sources: List[Dict[str, str]] = []
    generated_at: Optional[str] = None
    model_version: str
    tokens_used: int


# Document Generation
class DocumentGenerationRequest(BaseModel):
    """Request for document generation"""
    case_id: str
    document_type: str  # 'intake_form', 'discovery', 'interrogatory', etc.
    case_data: Dict[str, Any]
    template_variables: Optional[Dict[str, str]] = {}
    instructions: Optional[str] = None


class DocumentGenerationResponse(BaseModel):
    """Response from document generation"""
    case_id: str
    document_type: str
    generated_content: str
    requires_review: bool = True
    review_notes: List[str] = []
    generated_at: Optional[str] = None
    model_version: str
    tokens_used: int


# Chat
class ChatRequest(BaseModel):
    """Request for chat interaction"""
    user_id: str
    message: str
    conversation_id: Optional[str] = None
    conversation_history: Optional[List[Dict[str, str]]] = []
    case_context: Optional[Dict[str, Any]] = {}


class ChatResponse(BaseModel):
    """Response from chat interaction"""
    response: str
    conversation_id: Optional[str] = None
    suggested_actions: List[str] = []
    model_version: str
    tokens_used: int


# Entity Extraction
class EntityExtractionRequest(BaseModel):
    """Request for entity extraction"""
    text: str
    entity_types: Optional[List[str]] = None


class EntityExtractionResponse(BaseModel):
    """Response from entity extraction"""
    entities: Dict[str, List[str]]
    confidence_score: float = Field(ge=0.0, le=1.0)
    tokens_used: int


# Text Classification
class ClassificationRequest(BaseModel):
    """Request for text classification"""
    text: str
    categories: List[str]


class ClassificationResponse(BaseModel):
    """Response from classification"""
    category: str
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str
    tokens_used: int
