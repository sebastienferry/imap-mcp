#!/bin/bash

# Start server in background
source venv/bin/activate
python server.py &
SERVER_PID=$!
echo "Server started with PID: $SERVER_PID"

# Wait for server to start
sleep 3

# Run test
echo "Running test..."
source venv/bin/activate
python test_server.py

# Clean up
kill $SERVER_PID
echo "Server stopped"