# IMAP MCP Server - Docker Setup

## Quick Start

### Build and Run

```bash
# Build the Docker image
docker-compose build

# Start the server
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the server
docker-compose down
```

### Configuration

Create a `.env` file with your Proton Bridge credentials:

```bash
PROTON_BRIDGE_USERNAME=your_proton_username
PROTON_BRIDGE_PASSWORD=your_proton_password
```

### Environment Variables

You can override any configuration via environment variables or by modifying the `docker-compose.yml` file.

### Accessing the Server

The MCP server will be available at:
- **Host**: `localhost`
- **Port**: `8080`

### Testing

```bash
# Test the server
docker-compose exec imap-mcp python test_with_creds.py
```

### Volumes

- `./certs`: Certificate files (mounted from host)
- `./logs`: Server logs (created automatically)

### Network

The container runs on a dedicated bridge network `imap-network`.

## Development

```bash
# Rebuild after code changes
docker-compose build --no-cache

# Run in development mode
docker-compose up
```

## Troubleshooting

- **Port conflicts**: Change the host port in `docker-compose.yml`
- **Certificate issues**: Ensure `certs/cert.pem` exists and is readable
- **IMAP connection**: Verify Proton Bridge is running on the host