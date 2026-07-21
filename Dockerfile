# Dockerfile for IMAP MCP Server
# Uses official Model Context Protocol Python SDK

# Use official Python 3.11 image (required by MCP SDK)
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt ./

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . ./

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Expose MCP port (stdio mode doesn't need port, but for HTTP/SSE it does)
EXPOSE 8000

# Command to run the MCP server (stdio transport by default)
CMD ["python", "mcp_server.py"]