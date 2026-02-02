from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List
import json
import logging
from .models import WebSocketMessage, MessageType, InterviewType
from .interview_engine import interview_engine
from .ollama_client import ollama_client

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, interview_id: str):
        await websocket.accept()
        self.active_connections[interview_id] = websocket
        logger.info(f"Client connected: {interview_id}")
    
    def disconnect(self, interview_id: str):
        if interview_id in self.active_connections:
            del self.active_connections[interview_id]
            logger.info(f"Client disconnected: {interview_id}")
    
    async def send_personal_message(self, interview_id: str, message: WebSocketMessage):
        if interview_id in self.active_connections:
            try:
                await self.active_connections[interview_id].send_json(message.dict())
            except Exception as e:
                logger.error(f"Error sending message to {interview_id}: {e}")
                self.disconnect(interview_id)
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections.values():
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

async def handle_websocket_connection(websocket: WebSocket, interview_id: str):
    logger.info(f"New WebSocket connection attempt for interview: {interview_id}")
    await manager.connect(websocket, interview_id)
    
    try:
        # Wait for client to choose interview type
        while True:
            logger.info(f"Waiting for message from {interview_id}...")
            data = await websocket.receive_json()
            logger.info(f"Received from {interview_id}: {data}")
            
            if data.get("type") == "start_interview":
                # Create interview session
                interview_type = InterviewType(data.get("interview_type", "mixed"))
                interview = interview_engine.create_interview(interview_id, interview_type)
                
                # Send first question
                first_question = interview.questions[0]
                question_msg = WebSocketMessage(
                    type=MessageType.AI_QUESTION,
                    text=first_question,
                    question=first_question,
                    question_number=1,
                    total_questions=len(interview.questions)
                )
                await manager.send_personal_message(interview_id, question_msg)
                
            elif data.get("type") == "user_response":
                # Process user response
                user_text = data.get("text", "").strip()
                
                if not user_text:
                    error_msg = WebSocketMessage(
                        type=MessageType.ERROR,
                        error="Empty response received"
                    )
                    await manager.send_personal_message(interview_id, error_msg)
                    continue
                
                # Get current question for context
                current_question = interview_engine.get_current_question(interview_id)
                
                # Add response to interview
                result = interview_engine.add_response(interview_id, user_text)
                
                if result["type"] == "interview_complete":
                    # Interview is complete
                    complete_msg = WebSocketMessage(
                        type=MessageType.INTERVIEW_COMPLETE,
                        text=result["text"],
                        responses=result.get("responses")
                    )
                    await manager.send_personal_message(interview_id, complete_msg)
                    
                    # Provide overall feedback
                    feedback = ollama_client.provide_feedback(
                        current_question or "Previous question",
                        user_text
                    )
                    
                    feedback_msg = WebSocketMessage(
                        type=MessageType.FEEDBACK,
                        text=f"Overall feedback (score: {feedback['score']}/10): {feedback['text']}"
                    )
                    await manager.send_personal_message(interview_id, feedback_msg)
                    
                else:
                    # Generate AI follow-up using Ollama
                    interview = interview_engine.get_interview(interview_id)
                    follow_up = ollama_client.generate_follow_up(
                        user_response=user_text,
                        original_question=current_question or "Previous question",
                        interview_type=interview.type.value if interview else "mixed"
                    )
                    
                    # Send next question with AI-generated follow-up
                    question_text = f"{follow_up} {result['text']}"
                    next_msg = WebSocketMessage(
                        type=MessageType.AI_QUESTION,
                        text=question_text,
                        question=result["question"],
                        question_number=result["question_number"],
                        total_questions=result["total_questions"]
                    )
                    await manager.send_personal_message(interview_id, next_msg)
                    
                    # Provide immediate feedback on the answer
                    feedback = ollama_client.provide_feedback(
                        current_question or "Previous question",
                        user_text
                    )
                    
                    feedback_msg = WebSocketMessage(
                        type=MessageType.FEEDBACK,
                        text=f"Quick feedback (score: {feedback['score']}/10): {feedback['text']}"
                    )
                    await manager.send_personal_message(interview_id, feedback_msg)
            
            elif data.get("type") == "request_feedback":
                # Provide feedback on last response
                interview = interview_engine.get_interview(interview_id)
                if interview and interview.responses:
                    last_response = interview.responses[-1]
                    feedback = ollama_client.provide_feedback(
                        last_response.question,
                        last_response.answer
                    )
                    
                    feedback_msg = WebSocketMessage(
                        type=MessageType.FEEDBACK,
                        text=f"Detailed feedback (score: {feedback['score']}/10): {feedback['text']}"
                    )
                    await manager.send_personal_message(interview_id, feedback_msg)
            
            elif data.get("type") == "end_interview":
                # End the interview
                end_msg = WebSocketMessage(
                    type=MessageType.INTERVIEW_COMPLETE,
                    text="Interview ended by user. Thank you for practicing!"
                )
                await manager.send_personal_message(interview_id, end_msg)
                break
            
            else:
                error_msg = WebSocketMessage(
                    type=MessageType.ERROR,
                    error=f"Unknown message type: {data.get('type')}"
                )
                await manager.send_personal_message(interview_id, error_msg)
                
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {interview_id}")
        manager.disconnect(interview_id)
    except json.JSONDecodeError:
        error_msg = WebSocketMessage(
            type=MessageType.ERROR,
            error="Invalid JSON received"
        )
        await manager.send_personal_message(interview_id, error_msg)
        manager.disconnect(interview_id)
    except Exception as e:
        logger.error(f"Error in WebSocket connection {interview_id}: {e}")
        error_msg = WebSocketMessage(
            type=MessageType.ERROR,
            error=f"Server error: {str(e)}"
        )
        await manager.send_personal_message(interview_id, error_msg)
        manager.disconnect(interview_id)