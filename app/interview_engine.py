import random
from datetime import datetime
from typing import Dict, List, Optional
from .models import InterviewType, InterviewState, InterviewResponse
import logging

logger = logging.getLogger(__name__)

class InterviewEngine:
    def __init__(self):
        self.interviews: Dict[str, InterviewState] = {}
        
        # Question banks
        self.question_banks = {
            InterviewType.MIXED: self._create_mixed_questions(),
            InterviewType.TECHNICAL: self._create_technical_questions(),
            InterviewType.BEHAVIORAL: self._create_behavioral_questions()
        }
    
    def _create_mixed_questions(self) -> List[str]:
        """Create a mixed interview question sequence"""
        base_questions = [
            "Hi! I'm your AI interviewer. Let's start with a quick introduction. Tell me about your professional background and what brings you here today.",
            "Great! Now, tell me about a technical project or challenge you're particularly proud of. What was your role and what did you accomplish?",
            "Interesting. Now let's talk about teamwork. Describe a time you had a conflict or disagreement with a team member. How did you handle it?",
            "Let's switch back to technical. How do you stay updated with the latest technologies and trends in your field?",
            "Now for a behavioral question: Tell me about a time you failed at something. What did you learn from that experience?",
            "Looking forward, where do you see your career in the next 3-5 years?",
            "Do you have any questions for me about this role or the interview process?"
        ]
        
        # Random technical concepts to insert
        tech_concepts = [
            "REST API design", "database optimization", "code review process", 
            "testing strategies", "system design", "performance monitoring"
        ]
        
        # Make questions slightly different each time
        questions = base_questions.copy()
        questions[3] = f"Let's switch back to technical. How do you approach {random.choice(tech_concepts)} in your projects?"
        
        return questions
    
    def _create_technical_questions(self) -> List[str]:
        """Technical interview questions"""
        concepts = [
            "microservices vs monoliths",
            "REST vs GraphQL",
            "SQL vs NoSQL databases",
            "containerization with Docker",
            "CI/CD pipelines",
            "caching strategies",
            "load balancing"
        ]
        
        questions = [
            "Let's start with your technical background. What's your experience level and which technologies are you most proficient with?"
        ]
        
        # Add 5 random technical questions
        selected_concepts = random.sample(concepts, min(5, len(concepts)))
        for concept in selected_concepts:
            questions.append(f"Explain {concept} to me as if I were a junior developer.")
        
        questions.append("What's your approach to learning a completely new technology or framework?")
        questions.append("Do you have any technical questions for me?")
        
        return questions
    
    def _create_behavioral_questions(self) -> List[str]:
        """Behavioral interview questions"""
        questions = [
            "Tell me about yourself and your work style.",
            "Describe a time you had to work under tight deadlines. How did you manage the pressure?",
            "Tell me about a time you had to persuade someone to see things your way.",
            "Describe a situation where you had to handle a difficult stakeholder or client.",
            "Give an example of a time you went above and beyond for a project.",
            "Tell me about a time you made a mistake at work. How did you handle it?",
            "Describe your ideal work environment and team culture.",
            "What questions do you have for me about the company culture?"
        ]
        
        return questions
    
    def create_interview(self, interview_id: str, interview_type: InterviewType) -> InterviewState:
        """Create a new interview session"""
        questions = self.question_banks.get(interview_type, self.question_banks[InterviewType.MIXED])
        
        interview = InterviewState(
            id=interview_id,
            type=interview_type,
            created_at=datetime.now(),
            questions=questions,
            current_question_index=0,
            responses=[],
            completed=False
        )
        
        self.interviews[interview_id] = interview
        logger.info(f"Created interview {interview_id} of type {interview_type}")
        return interview
    
    def add_response(self, interview_id: str, answer: str) -> Dict:
        """Add a user response and get next question or completion"""
        if interview_id not in self.interviews:
            raise ValueError(f"Interview {interview_id} not found")
        
        interview = self.interviews[interview_id]
        
        # Get current question before incrementing
        current_question = interview.questions[interview.current_question_index]
        
        # Store the response
        response = InterviewResponse(
            question=current_question,
            answer=answer,
            timestamp=datetime.now()
        )
        interview.responses.append(response)
        
        # Move to next question
        interview.current_question_index += 1
        
        # Check if interview is complete
        if interview.current_question_index >= len(interview.questions):
            interview.completed = True
            return {
                "type": "interview_complete",
                "text": "Thank you for completing the interview! Here's a summary of your responses.",
                "responses": [r.dict() for r in interview.responses]
            }
        
        # Get next question
        next_question = interview.questions[interview.current_question_index]
        
        return {
            "type": "next_question",
            "text": next_question,
            "question": next_question,
            "question_number": interview.current_question_index + 1,
            "total_questions": len(interview.questions)
        }
    
    def get_interview(self, interview_id: str) -> Optional[InterviewState]:
        """Get interview state"""
        return self.interviews.get(interview_id)
    
    def get_current_question(self, interview_id: str) -> Optional[str]:
        """Get current question for an interview"""
        interview = self.get_interview(interview_id)
        if interview and interview.current_question_index < len(interview.questions):
            return interview.questions[interview.current_question_index]
        return None
    
    def get_progress(self, interview_id: str) -> Dict:
        """Get interview progress"""
        interview = self.get_interview(interview_id)
        if not interview:
            return {}
        
        return {
            "current": interview.current_question_index + 1,
            "total": len(interview.questions),
            "completed": interview.completed,
            "percentage": ((interview.current_question_index) / len(interview.questions)) * 100
        }

# Global instance
interview_engine = InterviewEngine()