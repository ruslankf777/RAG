# TAU RAG MongoDB Database Setup

This directory contains the MongoDB database setup for the TAU RAG system, including document tracking, registry management, and integration storage.

## Quick Start

1. **Start the database:**
   ```bash
   python run_db.py start
   ```

2. **Check status:**
   ```bash
   python run_db.py status
   ```

3. **View logs:**
   ```bash
   python run_db.py logs
   ```

4. **Stop the database:**
   ```bash
   python run_db.py stop
   ```

## Database Configuration (Example)

- **Database Name:** `tau_rag`
- **Username:** `admin`
- **Password:** `tau_password_2024`
- **Port:** `27017`
- **Mongo Express:** `http://localhost:8081`

## Collections

The database automatically creates the following collections:

### 1. `config`
Stores system configuration settings:
- System settings (file size limits, supported types, etc.)
- Contextual RAG settings
- Database connection settings

### 2. `document_registry`
Tracks all uploaded and indexed documents:
- File metadata (name, size, hash, type)
- Upload timestamp and processing status
- Operation ID and chunk information
- Document status (indexed, failed, deleted)

### 3. `integrations`
Manages external integrations:
- Integration type and configuration
- Connection status and credentials
- Last sync timestamp

### 4. `document_operations`
Audit trail for document operations:
- Upload, delete, modify operations
- User ID and timestamp
- Operation details and results

### 5. `document_chunks`
Links documents to their vector chunks:
- Document ID to chunk mapping
- Vector ID references
- Chunk metadata

## Available Commands

| Command | Description |
|---------|-------------|
| `start` | Start MongoDB and Mongo Express |
| `stop` | Stop all database services |
| `restart` | Restart the database |
| `status` | Show container status |
| `logs` | View database logs |
| `presetup` | Run initialization script manually |
| `cleanup` | Remove all data and containers |

## Connection String

For application use:
```
mongodb://admin:tau_password_2024@localhost:27017/tau_rag
```

## Web Interface (Example)

Access Mongo Express at `http://localhost:8081`:
- Username: `admin`
- Password: `tau_password_2024`

## Prerequisites

- Docker and Docker Compose installed
- Ports 27017 and 8081 available
- Sufficient disk space for data persistence

## Troubleshooting

1. **Port conflicts:** Ensure ports 27017 and 8081 are not in use
2. **Permission issues:** Run with appropriate Docker permissions
3. **Data persistence:** Data is stored in Docker volumes
4. **Initialization:** The presetup script runs automatically on first startup

## Development

To modify the database schema:
1. Edit `presetup.js` to add new collections or indexes
2. Restart the database: `python run_db.py restart`
3. The changes will be applied automatically

## Security Notes

- Default credentials are for development only
- Change passwords for production deployment
- Consider using environment variables for sensitive data
- Enable authentication and network security for production 