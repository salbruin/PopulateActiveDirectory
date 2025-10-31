"""
AI Service
Handles all Claude AI integration for document analysis, recommendations, and case law research
"""
import sys
sys.path.insert(0, '/app')

from fastapi import FastAPI, HTTPException, status, UploadFile, File
from typing import Optional, List
import uvicorn

from shared.config import AIServiceSettings
from shared.cache import init_cache, get_cache
from shared.logging import configure_logging, get_logger
from shared.middleware import setup_middleware

from claude_client import ClaudeClient
from schemas import (
    DocumentAnalysisRequest, DocumentAnalysisResponse,
    CaseRecommendationRequest, CaseRecommendationResponse,
    CaseLawResearchRequest, CaseLawResearchResponse,
    DocumentGenerationRequest, DocumentGenerationResponse,
    ChatRequest, ChatResponse
)
from document_processor import DocumentProcessor

# Initialize settings
settings = AIServiceSettings()

# Configure logging
configure_logging(settings.log_level, settings.log_format)
logger = get_logger(__name__)

# Initialize app
app = FastAPI(
    title="PI Law Platform - AI Service",
    description="AI-powered legal analysis and document processing",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Setup middleware
setup_middleware(app, settings)

# Initialize Claude client
claude_client = ClaudeClient(
    api_key=settings.claude_api_key,
    model=settings.claude_model,
    max_tokens=settings.claude_max_tokens
)

# Initialize document processor
document_processor = DocumentProcessor()


@app.on_event("startup")
async def startup():
    """Initialize connections on startup"""
    logger.info("Starting AI Service...")

    # Initialize cache
    cache = init_cache(settings.redis_url, settings.redis_cache_ttl)
    await cache.connect()

    logger.info("AI Service started successfully")


@app.on_event("shutdown")
async def shutdown():
    """Clean up on shutdown"""
    logger.info("Shutting down AI Service...")

    cache = get_cache()
    await cache.disconnect()

    logger.info("AI Service stopped")


# Health check endpoints
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "ai-service"}


@app.get("/ready")
async def readiness_check():
    """Readiness check endpoint"""
    return {"status": "ready", "service": "ai-service"}


# Document Analysis
@app.post("/analyze-document", response_model=DocumentAnalysisResponse)
async def analyze_document(request: DocumentAnalysisRequest):
    """
    Analyze a document and extract key information
    - Summarize content
    - Extract key facts
    - Identify relevant dates, parties, and events
    - Flag important medical or legal terms
    """
    try:
        logger.info(f"Analyzing document: {request.document_id}")

        # Check cache first
        cache = get_cache()
        cache_key = f"doc_analysis:{request.document_id}"

        if not request.force_refresh:
            cached_result = await cache.get(cache_key)
            if cached_result:
                logger.info(f"Returning cached analysis for document: {request.document_id}")
                return DocumentAnalysisResponse(**cached_result)

        # Prepare prompt for Claude
        analysis_prompt = f"""Analyze the following legal document and provide:

1. A concise summary (2-3 paragraphs)
2. Key facts and important details
3. Relevant dates, parties, and events
4. Any medical terms or diagnoses mentioned
5. Potential legal issues or concerns
6. Recommended next steps

Document Type: {request.document_type}
Document Content:
{request.document_text}

Please structure your response as JSON with these fields:
- summary: string
- key_facts: array of strings
- dates: array of objects with date and description
- parties: array of strings
- medical_terms: array of strings
- legal_issues: array of strings
- recommendations: array of strings
"""

        # Call Claude API
        response = await claude_client.analyze(
            prompt=analysis_prompt,
            context=request.case_context
        )

        result = DocumentAnalysisResponse(
            document_id=request.document_id,
            analysis=response["analysis"],
            confidence_score=response.get("confidence", 0.85),
            processing_time_ms=response.get("processing_time", 0),
            model_version=settings.claude_model,
            tokens_used=response.get("tokens_used", 0)
        )

        # Cache result
        await cache.set(cache_key, result.dict(), ttl=3600)

        logger.info(f"Document analysis completed: {request.document_id}")

        return result

    except Exception as e:
        logger.error(f"Document analysis error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document analysis failed: {str(e)}"
        )


# Case Recommendations
@app.post("/case-recommendations", response_model=CaseRecommendationResponse)
async def get_case_recommendations(request: CaseRecommendationRequest):
    """
    Analyze a case and provide AI-generated recommendations for next steps
    """
    try:
        logger.info(f"Generating recommendations for case: {request.case_id}")

        # Check cache
        cache = get_cache()
        cache_key = f"case_recs:{request.case_id}:{request.case_status}"

        if not request.force_refresh:
            cached_result = await cache.get(cache_key)
            if cached_result:
                logger.info(f"Returning cached recommendations for case: {request.case_id}")
                return CaseRecommendationResponse(**cached_result)

        # Prepare prompt
        recommendations_prompt = f"""As an AI legal assistant for personal injury cases in Georgia, analyze this case and provide strategic recommendations.

Case Information:
- Case Type: {request.case_type}
- Current Status: {request.case_status}
- Incident Date: {request.incident_date}
- Case Summary: {request.case_summary}
- Available Evidence: {', '.join(request.available_evidence)}
- Current Challenges: {', '.join(request.challenges or [])}

Provide detailed recommendations including:
1. Immediate next steps (prioritized)
2. Evidence that should be gathered
3. Witnesses to interview
4. Medical documentation needed
5. Legal strategies to consider
6. Timeline and deadlines to be aware of
7. Potential settlement value range
8. Risks and opportunities

Format as JSON with these fields:
- next_steps: array of prioritized action items
- evidence_needed: array of evidence types
- witnesses: array of witness types to interview
- medical_documentation: array of document types
- legal_strategies: array of strategy suggestions
- timeline: array of deadline objects
- settlement_estimate: object with min and max values
- risks: array of risk descriptions
- opportunities: array of opportunity descriptions
"""

        # Call Claude API
        response = await claude_client.analyze(
            prompt=recommendations_prompt,
            context={"case_documents": request.case_documents}
        )

        result = CaseRecommendationResponse(
            case_id=request.case_id,
            recommendations=response["analysis"],
            confidence_score=response.get("confidence", 0.80),
            generated_at=response.get("timestamp"),
            model_version=settings.claude_model,
            tokens_used=response.get("tokens_used", 0)
        )

        # Cache result for 1 hour
        await cache.set(cache_key, result.dict(), ttl=3600)

        logger.info(f"Case recommendations generated: {request.case_id}")

        return result

    except Exception as e:
        logger.error(f"Case recommendations error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate recommendations: {str(e)}"
        )


# Case Law Research
@app.post("/case-law-research", response_model=CaseLawResearchResponse)
async def research_case_law(request: CaseLawResearchRequest):
    """
    Research relevant case law and legal precedents for a case
    """
    try:
        logger.info(f"Researching case law for: {request.query}")

        # Check cache
        cache = get_cache()
        cache_key = f"case_law:{hash(request.query)}:{request.jurisdiction}"

        cached_result = await cache.get(cache_key)
        if cached_result:
            logger.info(f"Returning cached case law research")
            return CaseLawResearchResponse(**cached_result)

        # Prepare prompt
        research_prompt = f"""As a legal research assistant specializing in Georgia personal injury law, research and provide relevant case law and legal precedents.

Research Query: {request.query}
Jurisdiction: {request.jurisdiction}
Case Type: {request.case_type}
Specific Issues: {', '.join(request.specific_issues or [])}

Provide:
1. Relevant Georgia case law and precedents
2. Key legal principles and holdings
3. How these cases apply to the current situation
4. Statutes and regulations to consider
5. Arguments that could be made based on precedent
6. Potential counter-arguments

Format as JSON with:
- relevant_cases: array of case objects (name, citation, year, holding, relevance)
- legal_principles: array of principle descriptions
- applicable_statutes: array of statute objects
- arguments: array of argument suggestions
- counter_arguments: array of counter-argument descriptions
- research_notes: string with additional context
"""

        # Call Claude API
        response = await claude_client.analyze(
            prompt=research_prompt,
            context=request.case_context
        )

        result = CaseLawResearchResponse(
            query=request.query,
            jurisdiction=request.jurisdiction,
            research_results=response["analysis"],
            sources=response.get("sources", []),
            generated_at=response.get("timestamp"),
            model_version=settings.claude_model,
            tokens_used=response.get("tokens_used", 0)
        )

        # Cache for 24 hours (case law doesn't change frequently)
        await cache.set(cache_key, result.dict(), ttl=86400)

        logger.info(f"Case law research completed")

        return result

    except Exception as e:
        logger.error(f"Case law research error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Case law research failed: {str(e)}"
        )


# Document Generation
@app.post("/generate-document", response_model=DocumentGenerationResponse)
async def generate_document(request: DocumentGenerationRequest):
    """
    Generate legal documents using AI based on case information
    """
    try:
        logger.info(f"Generating {request.document_type} for case: {request.case_id}")

        # Prepare prompt based on document type
        document_prompts = {
            "intake_form": "Generate a comprehensive intake form for a personal injury case",
            "discovery": "Generate discovery requests tailored to this personal injury case",
            "interrogatory": "Generate interrogatories for the opposing party",
            "demand_letter": "Generate a demand letter to the opposing party or insurance company",
            "settlement_letter": "Generate a settlement proposal letter",
            "motion": "Generate a legal motion based on the specified grounds"
        }

        base_prompt = document_prompts.get(
            request.document_type,
            "Generate the requested legal document"
        )

        generation_prompt = f"""{base_prompt}

Case Information:
{request.case_data}

Template Variables:
{request.template_variables}

Instructions:
{request.instructions or 'Follow standard Georgia personal injury law practices'}

Generate a complete, professionally formatted document that:
1. Is legally sound and follows Georgia law
2. Is tailored to the specific case facts
3. Uses appropriate legal language
4. Includes all necessary sections
5. Is ready for attorney review and approval

Important: This is a draft for attorney review. Include [ATTORNEY REVIEW] tags where attorney input is needed.
"""

        # Call Claude API
        response = await claude_client.generate(
            prompt=generation_prompt,
            max_tokens=8000  # Longer documents
        )

        result = DocumentGenerationResponse(
            case_id=request.case_id,
            document_type=request.document_type,
            generated_content=response["content"],
            requires_review=True,
            review_notes=["This is an AI-generated draft. Attorney review and approval required before use."],
            generated_at=response.get("timestamp"),
            model_version=settings.claude_model,
            tokens_used=response.get("tokens_used", 0)
        )

        logger.info(f"Document generated: {request.document_type}")

        return result

    except Exception as e:
        logger.error(f"Document generation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document generation failed: {str(e)}"
        )


# Chat/Conversational AI
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Interactive chat with Claude for legal questions and assistance
    """
    try:
        logger.info(f"Processing chat request for user: {request.user_id}")

        # Build conversation context
        context_messages = []
        if request.conversation_history:
            context_messages = request.conversation_history

        # Add system context
        system_context = """You are an AI legal assistant specializing in personal injury law in Georgia.
You help attorneys by:
- Answering legal questions
- Providing case analysis
- Suggesting strategies
- Researching legal issues
- Drafting document sections

Always remind users that you are an AI assistant and your suggestions should be reviewed by a licensed attorney.
"""

        # Call Claude API with conversation
        response = await claude_client.chat(
            message=request.message,
            conversation_history=context_messages,
            system_context=system_context,
            case_context=request.case_context
        )

        result = ChatResponse(
            response=response["message"],
            conversation_id=request.conversation_id,
            suggested_actions=response.get("suggested_actions", []),
            model_version=settings.claude_model,
            tokens_used=response.get("tokens_used", 0)
        )

        logger.info(f"Chat response generated")

        return result

    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Chat failed: {str(e)}"
        )


# File upload and processing
@app.post("/upload-and-analyze")
async def upload_and_analyze(
    file: UploadFile = File(...),
    case_id: Optional[str] = None,
    document_type: Optional[str] = None
):
    """
    Upload a document file and analyze it with AI
    """
    try:
        logger.info(f"Processing uploaded file: {file.filename}")

        # Read file content
        content = await file.read()

        # Process based on file type
        if file.filename.endswith('.pdf'):
            text = await document_processor.extract_text_from_pdf(content)
        elif file.filename.endswith(('.doc', '.docx')):
            text = await document_processor.extract_text_from_docx(content)
        elif file.filename.endswith('.txt'):
            text = content.decode('utf-8')
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file type"
            )

        # Analyze the extracted text
        analysis_request = DocumentAnalysisRequest(
            document_id=case_id or "uploaded",
            document_type=document_type or "uploaded_document",
            document_text=text,
            case_context={}
        )

        result = await analyze_document(analysis_request)

        logger.info(f"File processed and analyzed: {file.filename}")

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File upload and analysis error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"File processing failed: {str(e)}"
        )


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.app_host,
        port=8003,
        reload=settings.app_debug,
        log_level=settings.log_level.lower(),
    )
