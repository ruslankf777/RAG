// MongoDB Presetup Script for TAU RAG System
// This script runs on database startup to ensure required collections exist
// Includes all configuration data directly (no migration needed)

print('Starting TAU RAG database initialization...');

// Switch to the tau_rag database
db = db.getSiblingDB('tau_rag');

// Create collections if they don't exist
const collections = [
    'configs',
    'document_registry', 
    'integrations',
    'document_operations',
    'document_chunks'
];

collections.forEach(collectionName => {
    if (!db.getCollectionNames().includes(collectionName)) {
        db.createCollection(collectionName);
        print(`Created collection: ${collectionName}`);
    } else {
        print(`Collection already exists: ${collectionName}`);
    }
});

// Create indexes for document_registry collection
const documentRegistry = db.document_registry;

// Create indexes for efficient querying
documentRegistry.createIndex({ "filename": 1 });
documentRegistry.createIndex({ "upload_timestamp": -1 });
documentRegistry.createIndex({ "file_hash": 1 }, { unique: true });
documentRegistry.createIndex({ "status": 1 });
documentRegistry.createIndex({ "file_type": 1 });
documentRegistry.createIndex({ "operation_id": 1 });

// Create indexes for document_operations collection
const documentOperations = db.document_operations;

documentOperations.createIndex({ "operation_timestamp": -1 });
documentOperations.createIndex({ "operation_type": 1 });
documentOperations.createIndex({ "document_id": 1 });
documentOperations.createIndex({ "user_id": 1 });

// Create indexes for document_chunks collection
const documentChunks = db.document_chunks;

documentChunks.createIndex({ "document_id": 1 });
documentChunks.createIndex({ "chunk_id": 1 });
documentChunks.createIndex({ "vector_id": 1 });

// Create indexes for integrations collection
const integrations = db.integrations;

integrations.createIndex({ "integration_type": 1 });
integrations.createIndex({ "status": 1 });
integrations.createIndex({ "created_at": -1 });

// Create indexes for configs collection
const configs = db.configs;

configs.createIndex({ "config_key": 1 }, { unique: true });
configs.createIndex({ "config_type": 1 });
configs.createIndex({ "created_at": -1 });
configs.createIndex({ "updated_at": -1 });

// Insert comprehensive configuration if configs collection is empty
if (configs.countDocuments() === 0) {
    print('No configuration found, inserting comprehensive configuration...');
    
    configs.insertMany([
        {
            config_key: "system_settings",
            config_type: "system",
            data: {
                max_file_size_mb: 50,
                supported_file_types: [
                    ".txt", ".csv", ".md", ".markdown", ".rst"
                    // ".pdf", ".docx"  // TODO: Add support for these file types
                ],
                chunk_size: 1000,
                chunk_overlap: 200,
                vector_dimension: 1536,
                max_concurrent_indexing: 2,
                retention_days: 90,
                max_documents_per_batch: 1000,
                enable_duplicate_detection: true,
                enable_file_validation: true,
                host: "0.0.0.0",
                port: 8000,
                debug: false,
                upload_dir: "./output"
            },
            created_at: new Date(),
            updated_at: new Date(),
            version: "1.0"
        },


        {
            config_key: "document_tracking_settings",
            config_type: "document_tracking",
            data: {
                enable_document_registry: true,
                enable_audit_trail: true,
                enable_soft_delete: true,
                enable_versioning: false,
                max_versions_per_document: 5,
                enable_automatic_cleanup: true,
                cleanup_interval_hours: 24,
                enable_storage_optimization: true,
                orphaned_vector_cleanup_days: 30
            },
            created_at: new Date(),
            updated_at: new Date(),
            version: "1.0"
        },
        {
            config_key: "security_settings",
            config_type: "security",
            data: {
                enable_authentication: true,
                enable_authorization: true,
                session_timeout_minutes: 60,
                max_login_attempts: 5,
                password_min_length: 8,
                enable_api_rate_limiting: true,
                max_requests_per_minute: 100,
                enable_cors: true,
                allowed_origins: ["http://localhost:3000", "http://localhost:3001"]
            },
            created_at: new Date(),
            updated_at: new Date(),
            version: "1.0"
        },
        {
            config_key: "logging_settings",
            config_type: "logging",
            data: {
                log_level: "INFO",
                enable_file_logging: true,
                enable_console_logging: true,
                log_file_path: "./logs/tau_rag.log",
                max_log_file_size_mb: 100,
                max_log_files: 10,
                enable_structured_logging: true,
                enable_performance_logging: true
            },
            created_at: new Date(),
            updated_at: new Date(),
            version: "1.0"
        },
        {
            config_key: "api_settings",
            config_type: "api",
            data: {
                host: "0.0.0.0",
                port: 8000,
                enable_swagger_ui: true,
                enable_reload: true,
                workers: 4,
                enable_compression: true,
                max_request_size_mb: 100,
                enable_request_logging: true,
                enable_response_caching: true,
                cache_ttl_seconds: 300
            },
            created_at: new Date(),
            updated_at: new Date(),
            version: "1.0"
        },

        {
            config_key: "llm_settings",
            config_type: "llm",
            data: {
                provider: "openai",
                model: "gpt-4.1",
                temperature: 0.7,
                max_tokens: 2000,
                enable_streaming: true,
                enable_function_calling: true,
                max_retries: 3,
                timeout_seconds: 60,
                enable_fallback_models: true,
                fallback_models: ["gpt-4.1-mini", "claude-3-7-sonnet-latest"]
            },
            created_at: new Date(),
            updated_at: new Date(),
            version: "1.0"
        },
        {
            config_key: "monitoring_settings",
            config_type: "monitoring",
            data: {
                enable_health_checks: true,
                enable_metrics_collection: true,
                enable_performance_monitoring: true,
                metrics_retention_days: 30,
                enable_alerting: false,
                alert_thresholds: {
                    cpu_usage_percent: 80,
                    memory_usage_percent: 80,
                    disk_usage_percent: 90,
                    response_time_ms: 5000
                },
                enable_dashboard: true,
                dashboard_port: 8080
            },
            created_at: new Date(),
            updated_at: new Date(),
            version: "1.0"
        },


        {
            config_key: "retriever_config",
            config_type: "retrieval",
            data: {
                chroma: {
                    search_type: "mmr",
                    k: 8,
                    // fetch_k: 20,  // REMOVED: Not supported in ChromaDB 1.0.x
                    lambda_mult: 0.7
                },
                bm25: {
                    k: 8
                },
                parent_doc: {
                    k: 6,
                    parent_chunk_size: 2000,
                    parent_chunk_overlap: 200,
                    child_chunk_size: 400,
                    child_chunk_overlap: 50
                },
                ensemble_weights: [0.4, 0.3, 0.3]
            },
            created_at: new Date(),
            updated_at: new Date(),
            version: "1.0"
        },
        {
            config_key: "api_keys",
            config_type: "security",
            data: {
                // API keys will be empty - they should be set via environment variables
                // or through the application's secure key management
                openai_api_key: "",
                anthropic_api_key: "",
                google_api_key: "",
                voyage_api_key: "",
                cohere_api_key: "",
                github_token: "",
                langchain_api_key: ""
            },
            created_at: new Date(),
            updated_at: new Date(),
            version: "1.0",
            encrypted: false  // Will be encrypted when keys are set
        },
        {
            config_key: "setup_status",
            config_type: "system",
            data: {
                initialized: true,
                presetup_completed: true,
                configuration_ready: true,
                presetup_timestamp: new Date(),
                note: "Configuration loaded directly from presetup.js - no migration needed"
            },
            created_at: new Date(),
            updated_at: new Date(),
            version: "1.0"
        }
    ]);
    print('Inserted comprehensive configuration directly from presetup.js');
} else {
    print('Configuration already exists, skipping insertion');
}

// Insert integrations if integrations collection is empty
if (integrations.countDocuments() === 0) {
    print('No integrations found, inserting default integrations...');
    
    integrations.insertMany([
        {
            name: "DocumentSet",
            type: "contextual",
            connection_string: "",
            config: {
                chroma_db: "./data/chroma_db_contextual",
                chroma_db_parent: "./data/chroma_db_contextual_parent",
                bm25_path: "./data/chroma_db_contextual/bm25_contextual_documents.pkl",
                collection_name: "tau_rag_documents",
                embedding_model: "text-embedding-ada-002",
                enable_metadata_filtering: true,
                enable_similarity_search: true,
                max_results: 20,
                similarity_threshold: 0.7,
                enable_hybrid_search: true,
                bm25_weight: 0.3,
                vector_weight: 0.7,
                context_window_size: 5,
                max_context_length: 2000,
                enable_contextual_search: true,
                context_generation_timeout: 300,
                max_contexts_per_document: 10,
                enable_reranking: false,
                reranking_method: "embedding",
                reranking_top_k: 10,
                parallel_threads: 5,
                context_generation_model: "gpt-4.1-mini",
                llm_provider: "openai",
                anthropic_model: "claude-3-7-sonnet-latest",
                openai_model: "gpt-4.1",
                google_model: "gemini-1.5-pro"
            },
            active: true,
            status: "active",
            created_at: new Date(),
            updated_at: new Date(),
            version: "1.0"
        },
        {
            name: "TestData",
            type: "sql",
            connection_string: "sqlite:///./data/db/test_data.db",
            config: {
                max_connections: 10,
                timeout_seconds: 30,
                enable_connection_pooling: true,
                max_pool_size: 50,
                min_pool_size: 5,
                max_idle_time_ms: 30000
            },
            active: true,
            status: "active",
            created_at: new Date(),
            updated_at: new Date(),
            version: "1.0"
        }
    ]);
    print('Inserted default integrations into integrations collection');
} else {
    print('Integrations already exist, skipping insertion');
}

print('TAU RAG database initialization completed successfully!'); 
print('Configuration is ready - using integration-based configuration!');
print('Default integrations created: DocumentSet (contextual) and TestData (sql)');
print('Note: API keys should be set via environment variables or secure key management'); 