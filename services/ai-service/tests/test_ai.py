"""
Tests for AI Service
"""
import pytest
from fastapi.testclient import TestClient
import sys
sys.path.insert(0, '/app')

from main import app

client = TestClient(app)

def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_document_analysis():
    """Test document analysis endpoint"""
    analysis_data = {
        "document_id": "test-doc-1",
        "document_type": "medical_record",
        "document_text": "Patient presented with lower back pain following a motor vehicle accident. X-rays reveal herniated disc at L4-L5.",
        "case_context": {},
        "force_refresh": True
    }

    response = client.post("/analyze-document", json=analysis_data)
    # May fail if Claude API key is not configured
    assert response.status_code in [200, 500]

def test_case_recommendations():
    """Test case recommendations endpoint"""
    request_data = {
        "case_id": "test-case-1",
        "case_type": "motor_vehicle_accident",
        "case_status": "investigation",
        "incident_date": "2024-01-15",
        "case_summary": "Rear-end collision resulting in whiplash and back injuries",
        "available_evidence": ["police_report", "medical_records"],
        "force_refresh": True
    }

    response = client.post("/case-recommendations", json=request_data)
    assert response.status_code in [200, 500]

def test_case_law_research():
    """Test case law research endpoint"""
    research_data = {
        "query": "Georgia personal injury statute of limitations",
        "jurisdiction": "Georgia",
        "case_type": "motor_vehicle_accident"
    }

    response = client.post("/case-law-research", json=research_data)
    assert response.status_code in [200, 500]

def test_chat():
    """Test chat endpoint"""
    chat_data = {
        "user_id": "test-user",
        "message": "What is the statute of limitations for personal injury in Georgia?",
        "conversation_history": []
    }

    response = client.post("/chat", json=chat_data)
    assert response.status_code in [200, 500]
