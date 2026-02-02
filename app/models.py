from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum

class InterviewType(str, Enum):
    MIXED = "mixed"
    TECHNICAL = "technical"
    BEHAVIORAL = "behavioral"

class MessageType(str, Enum):
    USER_RESPONSE = "user_response"
    AI_QUESTION = "ai_question"
    INTERVIEW_STARTED = "interview_started"
    INTERVIEW_COMPLETE = "interview_complete"
    FEEDBACK = "feedback"
    ERROR = "error"

class WebSocketMessage(BaseModel):
    type: MessageType
    text: Optional[str] = None
    question: Optional[str] = None
    question_number: Optional[int] = None
    total_questions: Optional[int] = None
    interview_id: Optional[str] = None
    responses: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None

class InterviewResponse(BaseModel):
    question: str
    answer: str
    timestamp: datetime

class InterviewState(BaseModel):
    id: str
    type: InterviewType
    created_at: datetime
    current_question_index: int = 0
    questions: List[str] = []
    responses: List[InterviewResponse] = []
    completed: bool = False