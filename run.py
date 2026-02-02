# In the root directory (ai-interview-backend/run.py)
import uvicorn
import logging

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("=" * 60)
    print("AI Interviewer Backend - Zero Cost Version")
    print("=" * 60)
    print("Starting server on http://localhost:8000")
    print("Make sure Ollama is running for full AI features")
    print("To start Ollama: ollama serve (in another terminal)")
    print("=" * 60)
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )