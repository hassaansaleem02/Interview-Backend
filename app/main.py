from fastapi import FastAPI, WebSocket, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import List, Dict, Any
import uvicorn
import logging
from .websocket_manager import handle_websocket_connection, manager
from .interview_engine import interview_engine, InterviewType
from .ollama_client import ollama_client
from .models import WebSocketMessage, MessageType

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Interviewer Backend",
    description="Zero-cost AI interview practice backend",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8000", "http://127.0.0.1:3000", "http://127.0.0.1:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "message": "AI Interviewer Backend",
        "status": "running",
        "cost": "$0",
        "features": [
            "WebSocket-based real-time interviews",
            "Local LLM with Ollama (Llama 3)",
            "Mixed/Technical/Behavioral interviews",
            "AI-generated follow-up questions",
            "Instant feedback scoring"
        ],
        "requirements": {
            "ollama": "Must be running locally on port 11434",
            "llama3": "Install with: ollama pull llama3:8b"
        }
    }

@app.get("/health")
async def health_check():
    ollama_status = "connected" if ollama_client.is_available else "disconnected"
    active_interviews = len(manager.active_connections)
    
    return {
        "status": "healthy",
        "ollama": ollama_status,
        "active_interviews": active_interviews,
        "timestamp": "now"  # You could add actual timestamp
    }

@app.get("/api/interview-types")
async def get_interview_types():
    return [
        {"id": "mixed", "name": "Mixed Interview", "description": "Technical + Behavioral questions"},
        {"id": "technical", "name": "Technical Interview", "description": "Focus on technical skills"},
        {"id": "behavioral", "name": "Behavioral Interview", "description": "Focus on soft skills"}
    ]

@app.post("/api/create-interview")
async def create_interview(interview_type: InterviewType = InterviewType.MIXED):
    import uuid
    interview_id = f"interview_{uuid.uuid4().hex[:8]}"
    
    interview = interview_engine.create_interview(interview_id, interview_type)
    
    return {
        "interview_id": interview_id,
        "interview_type": interview_type.value,
        "total_questions": len(interview.questions),
        "created_at": interview.created_at.isoformat()
    }

@app.get("/api/interview/{interview_id}")
async def get_interview(interview_id: str):
    interview = interview_engine.get_interview(interview_id)
    
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    
    return {
        "id": interview.id,
        "type": interview.type.value,
        "created_at": interview.created_at.isoformat(),
        "current_question": interview.current_question_index + 1,
        "total_questions": len(interview.questions),
        "completed": interview.completed,
        "responses": [
            {
                "question": r.question,
                "answer": r.answer,
                "timestamp": r.timestamp.isoformat()
            }
            for r in interview.responses
        ]
    }

@app.get("/api/interview/{interview_id}/progress")
async def get_interview_progress(interview_id: str):
    progress = interview_engine.get_progress(interview_id)
    
    if not progress:
        raise HTTPException(status_code=404, detail="Interview not found")
    
    return progress

@app.websocket("/ws/interview/{interview_id}")
async def websocket_endpoint(websocket: WebSocket, interview_id: str):
    await handle_websocket_connection(websocket, interview_id)

@app.get("/api/test-ollama")
async def test_ollama():
    """Test endpoint to verify Ollama is working"""
    if not ollama_client.is_available:
        return {
            "status": "error",
            "message": "Ollama is not available. Make sure it's running on localhost:11434",
            "instructions": "Run: ollama serve (in another terminal)"
        }
    
    # Test with a simple prompt
    try:
        test_response = ollama_client.generate_follow_up(
            user_response="I have 3 years of experience with Python",
            original_question="Tell me about your experience",
            interview_type="mixed"
        )
        
        return {
            "status": "success",
            "message": "Ollama is working correctly",
            "test_response": test_response,
            "model": ollama_client.model
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Ollama test failed: {str(e)}"
        }

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error"}
    )

if __name__ == "__main__":
    logger.info("Starting AI Interviewer Backend...")
    logger.info(f"Ollama available: {ollama_client.is_available}")
    
    if not ollama_client.is_available:
        logger.warning("Ollama is not running. Some features will use fallback responses.")
        logger.warning("To enable full AI features, run: ollama serve")
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )