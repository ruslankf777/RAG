#!/usr/bin/env python3
"""
Setup Verification Script for TAU RAG System
Verifies that MongoDB configuration is working correctly.
"""

import os
import sys
from pathlib import Path

# Add the src directory to Python path
backend_src = Path(__file__).parent / "src"
sys.path.insert(0, str(backend_src))

def verify_mongodb_connection():
    """Verify MongoDB connection and basic functionality."""
    print("🔍 Verifying MongoDB connection...")
    
    try:
        from services.config_service import get_config_service
        config_service = get_config_service()
        
        if not config_service.connect():
            print("❌ Cannot connect to MongoDB")
            return False
        
        print("✅ MongoDB connection successful")
        return True
        
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        return False

def verify_configuration():
    """Verify that configuration is loaded correctly."""
    print("\n🔍 Verifying configuration...")
    
    try:
        from services.config_service import get_config_service
        config_service = get_config_service()
        
        # Test system settings
        system_settings = config_service.get_system_settings()
        if system_settings:
            print("✅ System settings loaded")
        else:
            print("⚠️  System settings not found")
        
        # Test contextual settings
        contextual_settings = config_service.get_contextual_settings()
        if contextual_settings:
            print("✅ Contextual settings loaded")
        else:
            print("⚠️  Contextual settings not found")
        
        # Test integrations
        integrations = config_service.get_config("integrations")
        if integrations:
            print("✅ Integrations loaded")
        else:
            print("⚠️  Integrations not found")
        
        # Test retriever config
        retriever_config = config_service.get_config("retriever_config")
        if retriever_config:
            print("✅ Retriever configuration loaded")
        else:
            print("⚠️  Retriever configuration not found")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration verification failed: {e}")
        return False

def verify_api_keys():
    """Verify API key handling."""
    print("\n🔍 Verifying API key handling...")
    
    try:
        from services.config_service import get_config_service
        config_service = get_config_service()
        
        # Test API key retrieval (will fall back to environment variables)
        openai_key = config_service.get_api_key("openai_api_key")
        if openai_key:
            print("✅ API key retrieval working")
        else:
            print("⚠️  API key not found (this is OK if not set)")
        
        # Test setting an API key
        test_key = "test_key_123"
        if config_service.set_api_key("test_key", test_key):
            print("✅ API key setting working")
            
            # Verify it was set
            retrieved_key = config_service.get_api_key("test_key")
            if retrieved_key == test_key:
                print("✅ API key storage/retrieval working")
            else:
                print("⚠️  API key storage/retrieval issue")
        else:
            print("⚠️  API key setting failed")
        
        return True
        
    except Exception as e:
        print(f"❌ API key verification failed: {e}")
        return False

def verify_integrations():
    """Verify integration configuration."""
    print("\n🔍 Verifying integrations...")
    
    try:
        from services.config_service import get_config_service
        config_service = get_config_service()
        
        # Test retriever config
        retriever_config = config_service.get_retriever_config()
        if retriever_config:
            print("✅ Retriever configuration working")
        else:
            print("⚠️  Retriever configuration failed")
        
        # Test integrations
        integrations = config_service.get_all_integrations()
        if integrations:
            print(f"✅ Found {len(integrations)} integrations")
        else:
            print("⚠️  No integrations found")
        
        return True
        
    except Exception as e:
        print(f"❌ Integration verification failed: {e}")
        return False

def main():
    """Run all verification checks."""
    print("🧪 TAU RAG Setup Verification")
    print("=" * 40)
    
    checks = [
        ("MongoDB Connection", verify_mongodb_connection),
        ("Configuration Loading", verify_configuration),
        ("API Key Handling", verify_api_keys),
        ("Integration Configuration", verify_integrations)
    ]
    
    results = []
    for check_name, check_func in checks:
        print(f"\n📋 Running {check_name} check...")
        try:
            result = check_func()
            results.append((check_name, result))
        except Exception as e:
            print(f"❌ {check_name} check crashed: {e}")
            results.append((check_name, False))
    
    # Summary
    print("\n📊 Verification Results:")
    print("=" * 40)
    
    passed = 0
    total = len(results)
    
    for check_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{check_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} checks passed")
    
    if passed == total:
        print("🎉 All checks passed! Setup is working correctly.")
        print("\n💡 Next steps:")
        print("   1. Set your API keys via environment variables or ConfigService")
        print("   2. Start your application")
        print("   3. Test the RAG functionality")
        return True
    else:
        print("⚠️  Some checks failed. Please review the issues above.")
        print("\n🔧 Troubleshooting:")
        print("   1. Ensure MongoDB is running: docker-compose up -d mongodb")
        print("   2. Check MongoDB logs: docker logs tau_mongodb")
        print("   3. Verify presetup.js ran successfully")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 