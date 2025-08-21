#!/usr/bin/env python3
"""
Enhanced Production Indexing Script
Contextual RAG indexing with GPT-4o context generation only.
"""

import sys
import argparse
import os
from pathlib import Path

# Add the tau backend to path
sys.path.append(str(Path(__file__).parent / "tau" / "backend" / "src"))

from utils.indexing_utils import run_production_indexing
from services.config_service import get_config_service


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Contextual RAG System Indexing with GPT-4o",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Contextual indexing with GPT-4o (default)
  python run_indexing.py
  
  # Custom directories
  python run_indexing.py --data ./my_data --persist ./my_indices
  
  # Enable reranking
  python run_indexing.py --enable-reranking --rerank-method hybrid
  
  # Validate environment only
  python run_indexing.py --validate-env
        """
    )
    
    parser.add_argument(
        "--data",
        help="Data directory containing source documents (uses config default if not specified)"
    )
    
    parser.add_argument(
        "--persist",
        help="Persist directory for indices (uses config default if not specified)"
    )
    
    parser.add_argument(
        "--enable-reranking",
        action="store_true",
        help="Enable reranking for contextual mode"
    )
    
    parser.add_argument(
        "--rerank-method",
        choices=["embedding", "llm", "hybrid"],
        default="embedding",
        help="Reranking method (default: embedding)"
    )
    
    parser.add_argument(
        "--parallel-threads",
        type=int,
        help="Number of parallel threads for context generation (uses config default if not specified)"
    )
    
    parser.add_argument(
        "--validate-env",
        action="store_true",
        help="Validate environment and exit"
    )
    
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force indexing even if target directory exists"
    )
    
    return parser.parse_args()


def validate_environment():
    """Validate environment using unified ConfigService."""
    try:
        config_service = get_config_service()
        contextual_settings = config_service.get_contextual_settings()
        
        validation = {
            "openai_api_key_set": bool(os.getenv("OPENAI_API_KEY")),
            "anthropic_api_key_set": bool(os.getenv("ANTHROPIC_API_KEY")),
            "mongodb_connected": config_service.connect(),
            "data_directory_exists": True,
            "ready_for_contextual": True,
            "config_loaded": True
        }
        
        recommendations = []
        
        # Check API keys
        if not validation["openai_api_key_set"]:
            recommendations.append("Set OPENAI_API_KEY environment variable (required for GPT-4o contextual generation)")
        
        if not validation["anthropic_api_key_set"]:
            recommendations.append("Set ANTHROPIC_API_KEY environment variable (optional, for fallback)")
        
        if not validation["mongodb_connected"]:
            recommendations.append("MongoDB connection failed - check your database setup")
        
        # Determine if ready for contextual
        validation["ready_for_contextual"] = (
            validation["openai_api_key_set"] and 
            validation["mongodb_connected"]
        )
        
        return {
            "validation": validation,
            "recommendations": recommendations,
            "config": {
                "llm_provider": contextual_settings.llm_provider,
                "context_generation_model": contextual_settings.context_generation_model,
                "parallel_threads": contextual_settings.parallel_threads,
                "enabled": contextual_settings.enabled
            }
        }
        
    except Exception as e:
        return {
            "validation": {
                "openai_api_key_set": bool(os.getenv("OPENAI_API_KEY")),
                "anthropic_api_key_set": bool(os.getenv("ANTHROPIC_API_KEY")),
                "mongodb_connected": False,
                "data_directory_exists": True,
                "ready_for_contextual": False,
                "config_loaded": False
            },
            "recommendations": [
                f"Configuration service error: {e}",
                "Check MongoDB connection and configuration"
            ],
            "config": {
                "llm_provider": "unknown",
                "context_generation_model": "unknown",
                "parallel_threads": 5,
                "enabled": False
            }
        }


def validate_and_setup_environment(args):
    """Validate environment and setup configuration."""
    print("Validating Environment...")
    env_status = validate_environment()
    
    # Print environment status
    validation = env_status["validation"]
    config = env_status["config"]
    
    print(f"Environment Check:")
    print(f"  - OpenAI API Key: {'✅ OK' if validation['openai_api_key_set'] else '❌ MISSING'}")
    print(f"  - Anthropic API Key: {'✅ OK' if validation['anthropic_api_key_set'] else '⚠️  OPTIONAL'}")
    print(f"  - MongoDB Connection: {'✅ OK' if validation['mongodb_connected'] else '❌ FAILED'}")
    print(f"  - Configuration Loaded: {'✅ OK' if validation['config_loaded'] else '❌ FAILED'}")
    print(f"  - Ready for Contextual: {'✅ OK' if validation['ready_for_contextual'] else '❌ NO'}")
    
    if validation["config_loaded"]:
        print(f"\nConfiguration:")
        print(f"  - LLM Provider: {config['llm_provider']}")
        print(f"  - Context Model: {config['context_generation_model']}")
        print(f"  - Parallel Threads: {config['parallel_threads']}")
        print(f"  - Contextual Enabled: {config['enabled']}")
    
    # Print recommendations
    if env_status["recommendations"]:
        print(f"\nRecommendations:")
        for rec in env_status["recommendations"]:
            print(f"  - {rec}")
    
    # Check if we can proceed
    if not validation["ready_for_contextual"]:
        print(f"\n❌ ERROR: Cannot proceed with contextual indexing:")
        print(f"   Missing required API keys or MongoDB connection")
        print(f"   Please set up OPENAI_API_KEY and ensure MongoDB is running")
        return False
    
    # Check data directory
    data_dir = args.data or get_config_service().persist_directory  
    if not Path(data_dir).exists():
        print(f"\n❌ ERROR: Data directory not found: {data_dir}")
        print(f"   Create the directory or specify a different path with --data")
        return False
    
    validation["data_directory_exists"] = True
    return True


def setup_configuration(args):
    """Setup configuration based on arguments and unified ConfigService."""
    config_service = get_config_service()
    
    # Get configuration values
    contextual_settings = config_service.get_contextual_settings()
    system_settings = config_service.get_system_settings()
    
    # Determine data directory
    if args.data:
        data_directory = args.data
    else:
        data_directory = config_service._resolve_path(config_service.persist_directory)
    
    # Determine persist directory
    if args.persist:
        persist_directory = args.persist
    else:
        persist_directory = config_service.persist_directory
    
    # Determine parallel threads
    if args.parallel_threads:
        parallel_threads = args.parallel_threads
    else:
        parallel_threads = contextual_settings.parallel_threads
    
    return {
        "data_directory": data_directory,
        "persist_directory": persist_directory,
        "parallel_threads": parallel_threads,
        "contextual_settings": contextual_settings,
        "system_settings": system_settings
    }


def print_indexing_header(args, config):
    """Print indexing operation header."""
    print(f"\n🚀 Contextual RAG System Indexing")
    print("=" * 60)
    print(f"GPT-4o Contextual Document Processing & Retrieval")
    print()
    print(f"Data directory: {config['data_directory']}")
    print(f"Persist directory: {config['persist_directory']}")
    print(f"Supported file types: {', '.join(config['system_settings'].supported_file_types)}")
    print(f"Mode: contextual")
    print(f"Context generation: ✅ Enabled")
    print(f"LLM Provider: {config['contextual_settings'].llm_provider}")
    print(f"Context Model: {config['contextual_settings'].context_generation_model}")
    print(f"Parallel threads: {config['parallel_threads']}")
    
    if args.enable_reranking:
        print(f"Reranking: {args.rerank_method}")
    else:
        print(f"Reranking: Disabled")
    
    print()


def print_success_message(args, config):
    """Print success message with next steps."""
    print(f"\n🎉 SUCCESS: Contextual RAG Indexing completed!")
    print("\n📋 Next steps:")
    print("1. Your indices are now ready for production use")
    print("2. Run your TAU backend system")
    print("3. Enhanced retrieval is now available")
    
    print(f"\n📁 Files created:")
    print(f"  - {config['persist_directory']}/ (Chroma vectorstore)")
    print(f"  - {config['persist_directory'].replace('chroma_db_contextual', 'chroma_db_contextual_parent')}/ (Parent document store)")
    print(f"  - {config['persist_directory']}/bm25_contextual_documents.pkl (Contextual BM25)")
    print(f"  - {config['persist_directory']}/bm25_contextual_metadata.json (Contextual metadata)")
    print(f"  - {config['persist_directory']}/contextual_chunks.pkl (Processed chunks)")
    
    # Integration instructions
    print(f"\n🔗 Integration:")
    print(f"   Use ContextualAgenticVectorStoreManager for retrieval")
    print(f"   Configuration managed via unified ConfigService")
    
    print(f"\n🤖 Contextual Features:")
    print(f"   - GPT-4o context generation: ✅ Active")
    print(f"   - Enhanced retrieval accuracy: ✅ Enabled")
    print(f"   - Parallel processing: ✅ {config['parallel_threads']} threads")


def main():
    """Contextual indexing function with unified configuration."""
    args = parse_arguments()
    
    # Handle validation-only mode
    if args.validate_env:
        validate_and_setup_environment(args)
        return 0
    
    print("🚀 Contextual RAG System Indexing")
    print("=" * 50)
    print("Powered by GPT-4o Contextual Generation")
    print()
    
    # Validate environment
    if not validate_and_setup_environment(args):
        return 1
    
    # Setup configuration
    try:
        config = setup_configuration(args)
    except Exception as e:
        print(f"\n❌ Configuration setup failed: {e}")
        return 1
    
    # Check if target directory exists
    if Path(config['persist_directory']).exists() and not args.force:
        print(f"\n⚠️  WARNING: Target directory already exists: {config['persist_directory']}")
        print(f"   Use --force to overwrite or choose a different path with --persist")
        return 1
    
    # Print operation details
    print_indexing_header(args, config)
    
    # Run indexing
    try:
        success = run_production_indexing(
            data_directory=config['data_directory'],
            persist_directory=config['persist_directory'],
            enable_contextual=True  # Always enable contextual
        )
        
        if success:
            print_success_message(args, config)
            return 0
        else:
            print("\n❌ FAILED: Indexing failed!")
            print("Check the logs above for error details")
            return 1
            
    except KeyboardInterrupt:
        print(f"\n⏹️  Indexing cancelled by user")
        return 1
    except Exception as e:
        print(f"\n❌ FAILED: Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main()) 