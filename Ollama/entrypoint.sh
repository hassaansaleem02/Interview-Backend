#!/bin/bash

# Start Ollama server in the background
ollama serve &

# Wait for the server to start (it needs a few seconds)
sleep 5

# Pull the model
echo "--- Pulling Llama 3 ---"
ollama pull llama3

# Keep the container running by bringing the server back to foreground
wait