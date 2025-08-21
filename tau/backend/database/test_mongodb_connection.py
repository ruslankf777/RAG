#!/usr/bin/env python3
"""
MongoDB Connection and Authentication Test Script
Comprehensive testing of MongoDB connectivity, authentication, and configuration.
"""

import os
import sys
import subprocess
import time
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def print_header(title):
    """Print a formatted header."""
    print(f"\n{'='*60}")
    print(f"🔍 {title}")
    print(f"{'='*60}")

def print_success(message):
    """Print a success message."""
    print(f"✅ {message}")

def print_error(message):
    """Print an error message."""
    print(f"❌ {message}")

def print_warning(message):
    """Print a warning message."""
    print(f"⚠️  {message}")

def print_info(message):
    """Print an info message."""
    print(f"ℹ️  {message}")

def check_environment_variables():
    """Check if required environment variables are set."""
    print_header("Environment Variables Check")
    
    required_vars = [
        "MONGO_ROOT_USERNAME",
        "MONGO_ROOT_PASSWORD",
        "MONGO_DATABASE"
    ]
    
    optional_vars = [
        "MONGO_EXPRESS_USERNAME",
        "MONGO_EXPRESS_PASSWORD",
        "MONGO_DB_CONFIG"
    ]
    
    all_good = True
    
    # Check required variables
    for var in required_vars:
        value = os.getenv(var)
        if value:
            print_success(f"{var}: Set")
        else:
            print_error(f"{var}: Not set")
            all_good = False
    
    # Check optional variables
    for var in optional_vars:
        value = os.getenv(var)
        if value:
            print_success(f"{var}: Set")
        else:
            print_warning(f"{var}: Not set (optional)")
    
    return all_good

def check_docker_status():
    """Check if Docker and MongoDB container are running."""
    print_header("Docker Status Check")
    
    # Check if Docker is running
    try:
        result = subprocess.run(
            ["docker", "ps"], 
            capture_output=True, 
            text=True, 
            check=True
        )
        
        if "tau_mongodb" in result.stdout:
            print_success("MongoDB container is running")
            return True
        else:
            print_error("MongoDB container is not running")
            print_info("Run: cd backend/database && python run_db.py start")
            return False
            
    except (subprocess.CalledProcessError, FileNotFoundError):
        print_error("Docker is not running or not installed")
        return False

def test_mongodb_connection():
    """Test direct MongoDB connection."""
    print_header("MongoDB Connection Test")
    
    username = os.getenv("MONGO_ROOT_USERNAME")
    password = os.getenv("MONGO_ROOT_PASSWORD")
    database = os.getenv("MONGO_DATABASE", "tau_rag")
    
    if not username or not password:
        print_error("Cannot test connection: credentials not set")
        return False
    
    try:
        # Test connection using mongosh
        cmd = [
            "docker", "exec", "tau_mongodb", "mongosh",
            "--username", username,
            "--password", password,
            "--authenticationDatabase", "admin",
            "--eval", "db.runCommand({ping: 1})"
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        
        if "ok" in result.stdout and "1" in result.stdout:
            print_success("MongoDB connection successful")
            return True
        else:
            print_error("MongoDB connection failed")
            print_info(f"Output: {result.stdout}")
            print_info(f"Error: {result.stderr}")
            return False
            
    except subprocess.CalledProcessError as e:
        print_error(f"MongoDB connection failed: {e}")
        print_info(f"Error output: {e.stderr}")
        return False

def test_database_access():
    """Test database access and collections."""
    print_header("Database Access Test")
    
    username = os.getenv("MONGO_ROOT_USERNAME")
    password = os.getenv("MONGO_ROOT_PASSWORD")
    database = os.getenv("MONGO_DATABASE", "tau_rag")
    
    try:
        # Test database access
        cmd = [
            "docker", "exec", "tau_mongodb", "mongosh",
            "--username", username,
            "--password", password,
            "--authenticationDatabase", "admin",
            "--eval", f"use {database}; db.getCollectionNames()"
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        
        if "configs" in result.stdout or "setup_status" in result.stdout:
            print_success(f"Database '{database}' accessible")
            print_success("Collections found (presetup script has run)")
            return True
        else:
            print_warning(f"Database '{database}' accessible but no collections found")
            print_info("Run: cd backend/database && python run_db.py presetup")
            return False
            
    except subprocess.CalledProcessError as e:
        print_error(f"Database access failed: {e}")
        return False

def test_config_service():
    """Test ConfigService connection."""
    print_header("ConfigService Test")
    
    try:
        # Add the src directory to Python path
        backend_src = Path(__file__).parent / "src"
        sys.path.insert(0, str(backend_src))
        
        from services.config_service import get_config_service
        config_service = get_config_service()
        
        if not config_service:
            print_error("ConfigService not available")
            return False
        
        # Test connection
        if config_service.connect():
            print_success("ConfigService connection successful")
            
            # Test getting configurations
            try:
                system_settings = config_service.get_system_settings()
                if system_settings:
                    print_success("System settings loaded")
                else:
                    print_warning("System settings not found")
                
                contextual_settings = config_service.get_contextual_settings()
                if contextual_settings:
                    print_success("Contextual settings loaded")
                else:
                    print_warning("Contextual settings not found")
                
                return True
                
            except Exception as e:
                print_error(f"Failed to load configurations: {e}")
                return False
        else:
            print_error("ConfigService connection failed")
            return False
            
    except ImportError as e:
        print_error(f"ConfigService import failed: {e}")
        return False
    except Exception as e:
        print_error(f"ConfigService test failed: {e}")
        return False

def test_mongo_express():
    """Test Mongo Express access (if configured)."""
    print_header("Mongo Express Test")
    
    express_username = os.getenv("MONGO_EXPRESS_USERNAME")
    express_password = os.getenv("MONGO_EXPRESS_PASSWORD")
    
    if not express_username or not express_password:
        print_warning("Mongo Express credentials not configured")
        return True
    
    try:
        # Check if mongo-express container is running
        result = subprocess.run(
            ["docker", "ps"], 
            capture_output=True, 
            text=True, 
            check=True
        )
        
        if "tau_mongo_express" in result.stdout:
            print_success("Mongo Express container is running")
            print_info("Access at: http://localhost:8081")
            print_info(f"Username: {express_username}")
            print_info(f"Password: {express_password}")
            return True
        else:
            print_warning("Mongo Express container is not running")
            print_info("Use full docker-compose setup to enable Mongo Express")
            return True
            
    except subprocess.CalledProcessError:
        print_error("Cannot check Mongo Express status")
        return False

def run_presetup_test():
    """Test running the presetup script."""
    print_header("Presetup Script Test")
    
    try:
        # Run presetup script
        db_dir = Path(__file__).parent / "database"
        os.chdir(db_dir)
        
        result = subprocess.run(
            ["python", "run_db.py", "presetup"],
            capture_output=True,
            text=True,
            check=True
        )
        
        if "successfully" in result.stdout:
            print_success("Presetup script executed successfully")
            return True
        else:
            print_warning("Presetup script may have issues")
            print_info(f"Output: {result.stdout}")
            return False
            
    except subprocess.CalledProcessError as e:
        print_error(f"Presetup script failed: {e}")
        print_info(f"Error: {e.stderr}")
        return False
    except Exception as e:
        print_error(f"Presetup test failed: {e}")
        return False

def main():
    """Main test function."""
    print_header("MongoDB Connection and Authentication Test")
    
    tests = [
        ("Environment Variables", check_environment_variables),
        ("Docker Status", check_docker_status),
        ("MongoDB Connection", test_mongodb_connection),
        ("Database Access", test_database_access),
        ("ConfigService", test_config_service),
        ("Mongo Express", test_mongo_express),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print_error(f"{test_name} test failed with exception: {e}")
            results[test_name] = False
    
    # Summary
    print_header("Test Summary")
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print_success("All tests passed! MongoDB is properly configured and accessible.")
    else:
        print_error("Some tests failed. Please check the issues above.")
        
        # Provide troubleshooting tips
        print_header("Troubleshooting Tips")
        print_info("1. Make sure MongoDB container is running:")
        print_info("   cd backend/database && python run_db.py start")
        print_info("2. Check your .env file has all required variables")
        print_info("3. Run presetup script if collections are missing:")
        print_info("   cd backend/database && python run_db.py presetup")
        print_info("4. Check Docker logs:")
        print_info("   cd backend/database && python run_db.py logs")

if __name__ == "__main__":
    main() 