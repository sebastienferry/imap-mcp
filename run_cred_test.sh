#!/bin/bash

# Start server in background
source venv/bin/activate
python server.py &
SERVER_PID=$!
echo "Server started with PID: $SERVER_PID"

# Wait for server to start
sleep 3

# Run test with credentials
echo "Running test with credentials..."
source venv/bin/activate
python test_with_creds.py

# Clean up
kill $SERVER_PID
echo "Server stopped"