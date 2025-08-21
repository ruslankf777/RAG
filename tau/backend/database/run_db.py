#!/usr/bin/env python3
"""
MongoDB Database Management Script for TAU RAG System
Handles database startup, initialization, and management operations.
"""

import os
import sys
import subprocess
import time
import signal
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from root RAG directory (.env file)
root_dir = Path(__file__).parent.parent.parent.parent
env_file = root_dir / ".env"
load_dotenv(env_file)

class MongoDBManager:
    """Manages MongoDB database operations for TAU RAG system."""
    
    def __init__(self):
        self.db_dir = Path(__file__).parent
        self.docker_compose_file = self.db_dir / "docker-compose.yml"
        self.presetup_script = self.db_dir / "presetup.js"
        
        # Get credentials from environment variables
        self.mongo_username = os.getenv("MONGO_ROOT_USERNAME")
        self.mongo_password = os.getenv("MONGO_ROOT_PASSWORD")
        self.mongo_database = os.getenv("MONGO_DATABASE", "tau_rag")
        self.mongo_express_username = os.getenv("MONGO_EXPRESS_USERNAME")
        self.mongo_express_password = os.getenv("MONGO_EXPRESS_PASSWORD")
        
        # Validate required credentials
        if not self.mongo_username or not self.mongo_password:
            print("❌ Error: MONGO_ROOT_USERNAME and MONGO_ROOT_PASSWORD must be set in environment variables")
            print(f"Please set these in your .env file at: {env_file}")
            print("Expected format:")
            print("  MONGO_ROOT_USERNAME=admin")
            print("  MONGO_ROOT_PASSWORD=tau_password_2024")
            print("  MONGO_DATABASE=tau_rag")
            sys.exit(1)
        
        print(f"✅ Loaded MongoDB credentials from: {env_file}")
        print(f"   Username: {self.mongo_username}")
        print(f"   Database: {self.mongo_database}")
    
    def check_docker_installed(self) -> bool:
        """Check if Docker is installed and running."""
        try:
            result = subprocess.run(
                ["docker", "--version"], 
                capture_output=True, 
                text=True, 
                check=True
            )
            print(f"✓ Docker found: {result.stdout.strip()}")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("✗ Docker not found or not running")
            return False
    
    def check_docker_compose_installed(self) -> bool:
        """Check if Docker Compose is available."""
        try:
            result = subprocess.run(
                ["docker-compose", "--version"], 
                capture_output=True, 
                text=True, 
                check=True
            )
            print(f"✓ Docker Compose found: {result.stdout.strip()}")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            # Try docker compose (newer version)
            try:
                result = subprocess.run(
                    ["docker", "compose", "--version"], 
                    capture_output=True, 
                    text=True, 
                    check=True
                )
                print(f"✓ Docker Compose found: {result.stdout.strip()}")
                return True
            except (subprocess.CalledProcessError, FileNotFoundError):
                print("✗ Docker Compose not found")
                return False
    
    def start_database(self) -> bool:
        """Start the MongoDB database using Docker Compose."""
        if not self.check_docker_installed():
            return False
            
        if not self.check_docker_compose_installed():
            return False
        
        if not self.docker_compose_file.exists():
            print(f"✗ Docker Compose file not found: {self.docker_compose_file}")
            return False
        
        print("Starting MongoDB database...")
        print(f"Database directory: {self.db_dir}")
        print(f"Docker Compose file: {self.docker_compose_file}")
        print(f"Database: {self.mongo_database}")
        print(f"Username: {self.mongo_username}")
        
        try:
            # Change to database directory
            os.chdir(self.db_dir)
            
            # Start services
            result = subprocess.run(
                ["docker-compose", "up", "-d"],
                capture_output=True,
                text=True,
                check=True
            )
            
            print("✓ MongoDB database started successfully!")
            print(f"Database URL: mongodb://{self.mongo_username}:{self.mongo_password}@localhost:27017/{self.mongo_database}")
            print("Mongo Express URL: http://localhost:8081")
            if self.mongo_express_username and self.mongo_express_password:
                print(f"Mongo Express credentials: {self.mongo_express_username} / {self.mongo_express_password}")
            else:
                print("Mongo Express credentials: Not configured")
            
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"✗ Failed to start database: {e}")
            print(f"Error output: {e.stderr}")
            return False
    
    def stop_database(self) -> bool:
        """Stop the MongoDB database."""
        try:
            os.chdir(self.db_dir)
            result = subprocess.run(
                ["docker-compose", "down"],
                capture_output=True,
                text=True,
                check=True
            )
            print("✓ MongoDB database stopped successfully!")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"✗ Failed to stop database: {e}")
            return False
    
    def restart_database(self) -> bool:
        """Restart the MongoDB database."""
        print("Restarting MongoDB database...")
        if self.stop_database():
            time.sleep(2)  # Wait for containers to stop
            return self.start_database()
        return False
    
    def get_status(self) -> bool:
        """Get the status of the MongoDB database."""
        try:
            os.chdir(self.db_dir)
            result = subprocess.run(
                ["docker-compose", "ps"],
                capture_output=True,
                text=True,
                check=True
            )
            print("Database Status:")
            print(result.stdout)
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"✗ Failed to get status: {e}")
            return False
    
    def run_presetup_script(self) -> bool:
        """Run the presetup script manually."""
        if not self.presetup_script.exists():
            print(f"✗ Presetup script not found: {self.presetup_script}")
            return False
        
        try:
            # Connect to MongoDB and run the presetup script
            result = subprocess.run([
                "docker", "exec", "tau_mongodb", "mongosh",
                "--username", self.mongo_username,
                "--password", self.mongo_password,
                "--authenticationDatabase", "admin",
                "--file", "/presetup.js"
            ], capture_output=True, text=True, check=True)
            
            print("✓ Presetup script executed successfully!")
            print(result.stdout)
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"✗ Failed to run presetup script: {e}")
            print(f"Error output: {e.stderr}")
            return False
    
    def show_logs(self) -> bool:
        """Show database logs."""
        try:
            os.chdir(self.db_dir)
            result = subprocess.run(
                ["docker-compose", "logs", "-f"],
                capture_output=False,
                check=True
            )
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"✗ Failed to show logs: {e}")
            return False
    
    def cleanup(self) -> bool:
        """Clean up database (remove containers and volumes)."""
        try:
            os.chdir(self.db_dir)
            result = subprocess.run(
                ["docker-compose", "down", "-v", "--remove-orphans"],
                capture_output=True,
                text=True,
                check=True
            )
            print("✓ Database cleanup completed!")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"✗ Failed to cleanup: {e}")
            return False


def main():
    """Main function to handle command line arguments."""
    # Get the .env file path for display
    root_dir = Path(__file__).parent.parent.parent.parent
    env_file = root_dir / ".env"
    
    manager = MongoDBManager()
    
    if len(sys.argv) < 2:
        print("TAU RAG MongoDB Database Manager")
        print("Usage:")
        print("  python run_db.py start     - Start the database")
        print("  python run_db.py stop      - Stop the database")
        print("  python run_db.py restart   - Restart the database")
        print("  python run_db.py status    - Show database status")
        print("  python run_db.py logs      - Show database logs")
        print("  python run_db.py presetup  - Run presetup script")
        print("  python run_db.py cleanup   - Clean up database (removes data)")
        print(f"\nNote: MongoDB credentials must be set in: {env_file}")
        print("Required variables:")
        print("  - MONGO_ROOT_USERNAME")
        print("  - MONGO_ROOT_PASSWORD")
        print("  - MONGO_DATABASE (optional, defaults to 'tau_rag')")
        print("  - MONGO_EXPRESS_USERNAME (optional)")
        print("  - MONGO_EXPRESS_PASSWORD (optional)")
        return
    
    command = sys.argv[1].lower()
    
    if command == "start":
        manager.start_database()
    elif command == "stop":
        manager.stop_database()
    elif command == "restart":
        manager.restart_database()
    elif command == "status":
        manager.get_status()
    elif command == "logs":
        manager.show_logs()
    elif command == "presetup":
        manager.run_presetup_script()
    elif command == "cleanup":
        response = input("This will remove all database data. Are you sure? (y/N): ")
        if response.lower() == 'y':
            manager.cleanup()
        else:
            print("Cleanup cancelled.")
    else:
        print(f"Unknown command: {command}")
        print("Use 'python run_db.py' to see available commands.")


if __name__ == "__main__":
    main() 