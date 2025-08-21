#!/usr/bin/env python3

from src.services.config_service import get_config_service

def test_integrations():
    print("Testing integrations loading from MongoDB...")
    
    try:
        config = get_config_service()
        integrations = config.get_all_integrations()
        
        print(f"✅ Loaded {len(integrations)} integrations from MongoDB")
        
        for i, integration in enumerate(integrations, 1):
            print(f"   {i}. {integration['name']} ({integration['type']})")
            if integration['type'] == 'sql':
                print(f"      Connection: {integration.get('connectionString', 'N/A')}")
            elif integration['type'] == 'contextual':
                print(f"      Chroma DB: {integration.get('chroma_db_contextual', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error loading integrations: {e}")
        return False

if __name__ == "__main__":
    test_integrations() 