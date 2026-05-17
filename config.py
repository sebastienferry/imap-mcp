# IMAP MCP Server Configuration
import os

# Try to load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not available

class Config:
    # IMAP Server Settings
    IMAP_HOST = os.getenv('IMAP_HOST', '127.0.0.1')
    IMAP_PORT = int(os.getenv('IMAP_PORT', '1143'))
    IMAP_SSL = os.getenv('IMAP_SSL', 'False') == 'True'
    IMAP_CERT_FILE = os.getenv('IMAP_CERT_FILE', 'certs/cert.pem')
    
    # MCP Protocol Settings
    MCP_HOST = os.getenv('MCP_HOST', 'localhost')
    MCP_PORT = int(os.getenv('MCP_PORT', '8080'))
    
    # Authentication
    AUTH_REQUIRED = os.getenv('AUTH_REQUIRED', 'True').lower() == 'true'
    PROTON_BRIDGE_USERNAME = os.getenv('PROTON_BRIDGE_USERNAME', '')  # Set your Proton Bridge username
    PROTON_BRIDGE_PASSWORD = os.getenv('PROTON_BRIDGE_PASSWORD', '')  # Set your Proton Bridge password
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'server.log')