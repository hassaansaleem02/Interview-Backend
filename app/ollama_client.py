import requests
import json
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

class OllamaClient:
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self.model = "llama3:8b"  # Try "llama3:8b" or "llama3:7b" if memory issues
        self.is_available = self._check_availability()
        
        # Interview prompt templates
        self.prompts = {
            "follow_up": """Candidate said: "{user_response}"
Original question: "{original_question}"

Ask a relevant follow-up question (1 sentence max):""",
            
            "feedback": """Question: {question}
Answer: {answer}

Brief feedback (2 sentences max):"""
        }
    
    def _check_availability(self) -> bool:
        """Check if Ollama is running"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            logger.info(f"Ollama availability check: {response.status_code}")
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Ollama availability check failed: {e}")
            return False
    
    def generate_follow_up(self, 
                          user_response: str, 
                          original_question: str,
                          interview_type: str = "mixed") -> str:
        """Generate a follow-up question using Ollama"""
        if not self.is_available:
            return self._get_fallback_followup(interview_type)
        
        try:
            prompt = self.prompts["follow_up"].format(
                interview_type=interview_type,
                user_response=user_response[:500],  # Limit length
                original_question=original_question
            )
            
            logger.info(f"Sending follow-up request to Ollama: {prompt[:100]}...")
            
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "num_predict": 50
                    }
                },
                timeout=60
            )
            
            logger.info(f"Ollama follow-up response status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                follow_up = result.get("response", "").strip()
                logger.info(f"Ollama follow-up response: {follow_up[:50]}...")
                # Clean up the response
                follow_up = follow_up.replace('"', '').replace('\n', ' ')
                return follow_up if follow_up else self._get_fallback_followup(interview_type)
            else:
                logger.error(f"Ollama API error: {response.status_code} - {response.text}")
                return self._get_fallback_followup(interview_type)
                
        except Exception as e:
            logger.error(f"Error generating follow-up: {e}")
            return self._get_fallback_followup(interview_type)
    
    def provide_feedback(self, question: str, answer: str) -> Dict[str, Any]:
        """Provide feedback on an answer"""
        if not self.is_available:
            return self._get_fallback_feedback(question, answer)
        
        try:
            prompt = self.prompts["feedback"].format(
                question=question[:200],
                answer=answer[:500]
            )
            
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.5,
                        "num_predict": 80
                    }
                },
                timeout=45
            )
            
            if response.status_code == 200:
                result = response.json()
                feedback_text = result.get("response", "").strip()
                return {
                    "text": feedback_text,
                    "score": self._calculate_score(answer)
                }
            else:
                return self._get_fallback_feedback(question, answer)
                
        except Exception as e:
            logger.error(f"Error generating feedback: {e}")
            return self._get_fallback_feedback(question, answer)
    
    def _get_fallback_followup(self, interview_type: str) -> str:
        """Fallback questions if Ollama is unavailable"""
        fallbacks = {
            "mixed": [
                "Could you give me a specific example of that?",
                "What was the most challenging part of that experience?",
                "How did that situation help you grow professionally?",
                "What would you do differently if you faced that again?"
            ],
            "technical": [
                "Can you explain that in more technical detail?",
                "What alternatives did you consider?",
                "How would you optimize that solution?",
                "What metrics did you use to measure success?"
            ],
            "behavioral": [
                "How did you feel during that situation?",
                "What did you learn from that experience?",
                "How would you apply that learning in a new role?",
                "What feedback did you receive?"
            ]
        }
        
        import random
        return random.choice(fallbacks.get(interview_type, fallbacks["mixed"]))
    
    def _get_fallback_feedback(self, question: str, answer: str) -> Dict[str, Any]:
        """Fallback feedback if Ollama is unavailable"""
        strengths = []
        improvements = []
        
        if len(answer) > 100:
            strengths.append("Provided detailed response")
        elif len(answer) < 50:
            improvements.append("Could be more detailed")
        
        if "example" in answer.lower() or "for instance" in answer.lower():
            strengths.append("Used concrete examples")
        else:
            improvements.append("Add specific examples to strengthen your answer")
        
        if "i" in answer.lower() and "my" in answer.lower():
            strengths.append("Personalized the response")
        
        return {
            "text": f"Strengths: {', '.join(strengths) if strengths else 'Good start'}. "
                   f"Improvements: {', '.join(improvements) if improvements else 'Keep practicing!'}",
            "score": self._calculate_score(answer)
        }
    
    def _calculate_score(self, answer: str) -> int:
        """Simple heuristic scoring"""
        score = 5  # Base score
        
        # Length contributes
        if len(answer) > 200:
            score += 2
        elif len(answer) > 100:
            score += 1
        elif len(answer) < 30:
            score -= 1
        
        # Structure indicators
        if any(keyword in answer.lower() for keyword in ["because", "therefore", "resulted in"]):
            score += 1
        
        if "example" in answer.lower():
            score += 1
        
        # Clamp between 1 and 10
        return max(1, min(10, score))

# Global instance
ollama_client = OllamaClient()