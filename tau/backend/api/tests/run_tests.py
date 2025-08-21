#!/usr/bin/env python3
"""
Test runner script for TAU API integration tests
Provides convenient ways to run different test suites
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path

def run_command(cmd, description):
    """Run a command and handle output"""
    print(f"\n[RUNNING] {description}")
    print(f"Command: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"[PASS] {description} - SUCCESS")
        if result.stdout:
            print("STDOUT:", result.stdout[-500:])  # Last 500 chars
        return True
    except subprocess.CalledProcessError as e:
        print(f"[FAIL] {description} - FAILED")
        print("STDERR:", e.stderr)
        if e.stdout:
            print("STDOUT:", e.stdout[-500:])
        return False

def setup_test_environment():
    """Set up test environment variables"""
    os.environ["TEST_MODE"] = "true"
    # Set PYTHONPATH to include both backend/api and backend/src
    backend_api = str(Path(__file__).parent.parent)  # backend/api
    backend_src = str(Path(__file__).parent.parent.parent / "src")  # backend/src
    current_pythonpath = os.environ.get("PYTHONPATH", "")
    os.environ["PYTHONPATH"] = f"{backend_api}:{backend_src}:{current_pythonpath}"
    
    # Set minimal API keys if not present (for testing)
    if not os.getenv("OPENAI_API_KEY"):
        os.environ["OPENAI_API_KEY"] = "test-key-not-real"
    if not os.getenv("ANTHROPIC_API_KEY"):
        os.environ["ANTHROPIC_API_KEY"] = "test-key-not-real"

def run_basic_tests():
    """Run basic API tests (fast)"""
    # Change to tests directory first
    os.chdir(Path(__file__).parent)
    
    # Use sys.executable to ensure we use the same Python that's running this script
    cmd = [
        sys.executable, "-m", "pytest", 
        "test_api_integration.py::test_health_endpoint",
        "test_api_integration.py::test_root_endpoint", 
        "test_api_integration.py::TestDatabaseAPI::test_database_connection_success",
        "-v"
    ]
    return run_command(cmd, "Basic API Tests")

def run_integration_tests():
    """Run full integration tests (slower)"""
    os.chdir(Path(__file__).parent)
    cmd = [
        sys.executable, "-m", "pytest", 
        "test_api_integration.py",
        "-v", "-x"  # Stop on first failure
    ]
    return run_command(cmd, "Integration Tests")

def run_database_tests():
    """Run database-specific tests"""
    os.chdir(Path(__file__).parent)
    cmd = [
        sys.executable, "-m", "pytest", 
        "test_database_operations.py",
        "-v", "-x"
    ]
    return run_command(cmd, "Database Operations Tests")

def run_cleanup_tests():
    """Run cleanup utility tests"""
    os.chdir(Path(__file__).parent)
    cmd = [
        sys.executable, "-m", "pytest", 
        "test_cleanup_utils.py",
        "-v"
    ]
    return run_command(cmd, "Cleanup Utilities Tests")

def run_all_tests():
    """Run all tests"""
    os.chdir(Path(__file__).parent)
    cmd = [
        sys.executable, "-m", "pytest", 
        ".",
        "-v", "--tb=short"
    ]
    return run_command(cmd, "All Tests")

def check_dependencies():
    """Check that required dependencies are installed"""
    required_packages = [
        "fastapi",
        "pytest",
        "langchain",
        "chromadb"
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"[ERROR] Missing required packages: {', '.join(missing)}")
        print("Install with: pip install -e ../../")
        return False
    
    print("[OK] All required packages are installed")
    return True

def main():
    """Main test runner"""
    parser = argparse.ArgumentParser(description="Run TAU API integration tests")
    parser.add_argument("--basic", action="store_true", help="Run basic tests only")
    parser.add_argument("--integration", action="store_true", help="Run integration tests")
    parser.add_argument("--database", action="store_true", help="Run database tests")
    parser.add_argument("--cleanup", action="store_true", help="Run cleanup tests")
    parser.add_argument("--all", action="store_true", help="Run all tests")
    parser.add_argument("--check-deps", action="store_true", help="Check dependencies only")
    
    args = parser.parse_args()
    
    # Setup
    setup_test_environment()
    
    # Check dependencies first
    if not check_dependencies():
        return 1
    
    if args.check_deps:
        return 0
    
    # Default to basic tests if no specific test type selected
    if not any([args.basic, args.integration, args.database, args.cleanup, args.all]):
        args.basic = True
    
    # Run requested tests
    results = []
    
    if args.basic:
        results.append(run_basic_tests())
    
    if args.integration:
        results.append(run_integration_tests())
    
    if args.database:
        results.append(run_database_tests())
    
    if args.cleanup:
        results.append(run_cleanup_tests())
    
    if args.all:
        results.append(run_all_tests())
    
    # Summary
    passed = sum(results)
    total = len(results)
    
    print(f"\n[RESULTS] Test Results: {passed}/{total} test suites passed")
    
    if passed == total:
        print("[SUCCESS] All tests passed!")
        return 0
    else:
        print("[FAILED] Some tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())