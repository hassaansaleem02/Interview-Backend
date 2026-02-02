import requests
import asyncio
import websockets
import json
import sys

def test_ollama():
    print("1. Testing Ollama...")
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            models = response.json().get("models", [])
            if models:
                print(f"   ✅ Model: {models[0]['name']}")
                return True
            else:
                print("   ❌ No models found in Ollama")
                return False
        else:
            print(f"   ❌ Ollama not responding: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Cannot connect to Ollama: {e}")
        return False

def test_backend_health():
    print("\n2. Testing Backend Health...")
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            health = response.json()
            print(f"   ✅ Backend: {health.get('status', 'unknown')}")
            print(f"   ✅ Ollama: {health.get('ollama', 'unknown')}")
            return True
        else:
            print(f"   ❌ Backend health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Cannot connect to backend: {e}")
        return False

def test_backend_ollama():
    print("\n3. Testing Backend -> Ollama connection...")
    try:
        response = requests.get("http://localhost:8000/api/test-ollama", timeout=20)
        if response.status_code == 200:
            test_result = response.json()
            print(f"   ✅ {test_result.get('status', 'unknown')}")
            if test_result.get('status') == 'success':
                print(f"   ✅ Model: {test_result.get('model', 'unknown')}")
                return True
            return False
        else:
            print(f"   ❌ Test failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

async def test_websocket():
    print("\n4. Testing WebSocket...")
    try:
        async with websockets.connect("ws://localhost:8000/ws/interview/test123") as ws:
            print("   ✅ WebSocket connected")
            
            # Get welcome message
            welcome = await ws.recv()
            print("   ✅ Received welcome message")
            
            # Send start interview
            await ws.send(json.dumps({
                "type": "start_interview",
                "interview_type": "mixed"
            }))
            
            # Get first question
            response = await ws.recv()
            print("   ✅ Received first question")
            
            return True
    except Exception as e:
        print(f"   ❌ WebSocket error: {e}")
        return False

def main():
    print("=" * 50)
    print("AI INTERVIEWER BACKEND TEST")
    print("=" * 50)
    
    tests_passed = 0
    total_tests = 4
    
    # Test 1: Ollama
    if test_ollama():
        tests_passed += 1
    
    # Test 2: Backend Health
    if test_backend_health():
        tests_passed += 1
    
    # Test 3: Backend -> Ollama
    if test_backend_ollama():
        tests_passed += 1
    
    # Test 4: WebSocket
    try:
        if asyncio.run(test_websocket()):
            tests_passed += 1
    except Exception as e:
        print(f"   ❌ WebSocket test failed: {e}")
    
    print("\n" + "=" * 50)
    print(f"RESULTS: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("✅ ALL TESTS PASSED! Your backend is ready.")
    else:
        print(f"⚠️  {total_tests - tests_passed} test(s) failed")
        print("Check your setup and try again.")
    
    print("=" * 50)

if __name__ == "__main__":
    main()
    input("\nPress Enter to exit...")