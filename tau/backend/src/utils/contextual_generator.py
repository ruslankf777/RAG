"""
Contextualizer for Enhanced RAG
Generates context for document chunks using LLMs for improved retrieval accuracy.
Supports both Anthropic Claude and OpenAI GPT models.
"""

import os
import time
import threading
from typing import List, Dict, Any, Tuple, Optional, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
import anthropic
from openai import OpenAI


class AnthropicContextualizer:
    """
    Contextualizer using Anthropic Claude for generating chunk context.
    Includes prompt caching for cost optimization and token usage tracking.
    """
    
    DOCUMENT_CONTEXT_PROMPT = """
<document>
{doc_content}
</document>
"""

    CHUNK_CONTEXT_PROMPT = """
Here is the chunk we want to situate within the whole document
<chunk>
{chunk_content}
</chunk>

Please give a short succinct context to situate this chunk within the overall document for the purposes of improving search retrieval of the chunk.
Answer only with the succinct context and nothing else.
"""

    def __init__(self, 
                 api_key: Optional[str] = None, 
                 model: str = "claude-3-haiku-20240307",
                 max_tokens: int = 1000,
                 temperature: float = 0.0):
        """
        Initialize the contextualizer.
        
        Args:
            api_key: Anthropic API key (uses env var if None)
            model: Claude model to use for context generation
            max_tokens: Maximum tokens for context generation
            temperature: Temperature for context generation
        """
        if api_key is None:
            api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY must be provided or set in environment")
            
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        
        # Token usage tracking
        self.token_counts = {
            'input': 0,
            'output': 0,
            'cache_read': 0,
            'cache_creation': 0
        }
        self.token_lock = threading.Lock()
        
    def situate_context(self, doc: str, chunk: str) -> Tuple[str, Any]:
        """
        Generate context for a single chunk within its document.
        
        Args:
            doc: Full document content
            chunk: Chunk content to contextualize
            
        Returns:
            Tuple of (context_string, usage_info)
        """
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                messages=[
                    {
                        "role": "user", 
                        "content": self.DOCUMENT_CONTEXT_PROMPT.format(doc_content=doc) + "\n\n" + self.CHUNK_CONTEXT_PROMPT.format(chunk_content=chunk)
                    }
                ]
            )
            
            # Update token counts
            with self.token_lock:
                self.token_counts['input'] += response.usage.input_tokens
                self.token_counts['output'] += response.usage.output_tokens
            
            context = response.content[0].text.strip()
            
            return context, {
                'input_tokens': response.usage.input_tokens,
                'output_tokens': response.usage.output_tokens,
                'model': self.model
            }
            
        except Exception as e:
            print(f"Error generating context with Anthropic: {e}")
            return "", {'error': str(e)}
    
    def batch_contextualize(self, 
                          doc: str, 
                          chunks: List[str], 
                          parallel_threads: int = 5,
                          progress_callback: Optional[Callable[[int, int, float], None]] = None) -> List[str]:
        """
        Generate context for multiple chunks in parallel.
        
        Args:
            doc: Full document content
            chunks: List of chunk contents
            parallel_threads: Number of parallel threads
            progress_callback: Optional callback for progress updates
            
        Returns:
            List of context strings
        """
        contexts = [""] * len(chunks)
        
        def process_chunk(index: int, chunk: str) -> Tuple[int, str]:
            context, _ = self.situate_context(doc, chunk)
            return index, context
        
        with ThreadPoolExecutor(max_workers=parallel_threads) as executor:
            futures = [executor.submit(process_chunk, i, chunk) for i, chunk in enumerate(chunks)]
            
            completed = 0
            for future in as_completed(futures):
                index, context = future.result()
                contexts[index] = context
                completed += 1
                
                if progress_callback:
                    progress_callback(completed, len(chunks), completed / len(chunks))
        
        return contexts
    
    def contextualize_document_chunks(self, 
                                    doc_content: str, 
                                    chunks: List[Dict[str, Any]],
                                    parallel_threads: int = 5,
                                    progress_callback: Optional[Callable[[int, int, float], None]] = None) -> List[Dict[str, Any]]:
        """
        Contextualize document chunks with enhanced metadata.
        
        Args:
            doc_content: Full document content
            chunks: List of chunk dictionaries with 'content' and 'metadata'
            parallel_threads: Number of parallel threads
            progress_callback: Optional callback for progress updates
            
        Returns:
            List of enhanced chunk dictionaries
        """
        # Extract chunk contents
        chunk_contents = [chunk['content'] for chunk in chunks]
        
        # Generate contexts
        contexts = self.batch_contextualize(
            doc_content, 
            chunk_contents, 
            parallel_threads, 
            progress_callback
        )
        
        # Enhance chunks with contexts
        enhanced_chunks = []
        for i, (chunk, context) in enumerate(zip(chunks, contexts)):
            enhanced_chunk = chunk.copy()
            
            # Store original content
            enhanced_chunk['metadata']['original_content'] = chunk['content']
            
            # Create enhanced content with context
            if context:
                enhanced_content = f"Context: {context}\n\nContent: {chunk['content']}"
                enhanced_chunk['content'] = enhanced_content
                enhanced_chunk['metadata']['context'] = context
                enhanced_chunk['metadata']['contextualized'] = True
            else:
                enhanced_chunk['metadata']['contextualized'] = False
                enhanced_chunk['metadata']['context'] = ""
            
            enhanced_chunks.append(enhanced_chunk)
        
        return enhanced_chunks
    
    def get_token_usage_summary(self) -> Dict[str, Any]:
        """Get token usage summary."""
        with self.token_lock:
            return {
                'input_tokens': self.token_counts['input'],
                'output_tokens': self.token_counts['output'],
                'total_tokens': self.token_counts['input'] + self.token_counts['output'],
                'cache_reads': self.token_counts['cache_read'],
                'cache_creations': self.token_counts['cache_creation'],
                'model': self.model
            }
    
    def print_usage_summary(self):
        """Print token usage summary."""
        summary = self.get_token_usage_summary()
        print(f"\n🤖 Anthropic Contextualizer Usage Summary:")
        print(f"   Model: {summary['model']}")
        print(f"   Input tokens: {summary['input_tokens']:,}")
        print(f"   Output tokens: {summary['output_tokens']:,}")
        print(f"   Total tokens: {summary['total_tokens']:,}")
        print(f"   Cache reads: {summary['cache_reads']}")
        print(f"   Cache creations: {summary['cache_creations']}")


class OpenAIContextualizer:
    """
    Contextualizer using OpenAI GPT for generating chunk context.
    Compatible with GPT-4o and other OpenAI models.
    """
    
    DOCUMENT_CONTEXT_PROMPT = """
<document>
{doc_content}
</document>
"""

    CHUNK_CONTEXT_PROMPT = """
Here is the chunk we want to situate within the whole document
<chunk>
{chunk_content}
</chunk>

Please give a short succinct context to situate this chunk within the overall document for the purposes of improving search retrieval of the chunk.
Answer only with the succinct context and nothing else.
"""

    def __init__(self, 
                 api_key: Optional[str] = None, 
                 model: str = "gpt-4o",
                 max_tokens: int = 1000,
                 temperature: float = 0.0):
        """
        Initialize the contextualizer.
        
        Args:
            api_key: OpenAI API key (uses env var if None)
            model: OpenAI model to use for context generation
            max_tokens: Maximum tokens for context generation
            temperature: Temperature for context generation
        """
        if api_key is None:
            api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY must be provided or set in environment")
            
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        
        # Token usage tracking
        self.token_counts = {
            'input': 0,
            'output': 0,
            'cache_read': 0,
            'cache_creation': 0
        }
        self.token_lock = threading.Lock()
        
    def situate_context(self, doc: str, chunk: str) -> Tuple[str, Any]:
        """
        Generate context for a single chunk within its document.
        
        Args:
            doc: Full document content
            chunk: Chunk content to contextualize
            
        Returns:
            Tuple of (context_string, usage_info)
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                messages=[
                    {
                        "role": "user", 
                        "content": self.DOCUMENT_CONTEXT_PROMPT.format(doc_content=doc) + "\n\n" + self.CHUNK_CONTEXT_PROMPT.format(chunk_content=chunk)
                    }
                ]
            )
            
            # Update token counts
            with self.token_lock:
                self.token_counts['input'] += response.usage.prompt_tokens
                self.token_counts['output'] += response.usage.completion_tokens
            
            context = response.choices[0].message.content.strip()
            
            return context, {
                'input_tokens': response.usage.prompt_tokens,
                'output_tokens': response.usage.completion_tokens,
                'model': self.model
            }
            
        except Exception as e:
            print(f"Error generating context with OpenAI: {e}")
            return "", {'error': str(e)}
    
    def batch_contextualize(self, 
                          doc: str, 
                          chunks: List[str], 
                          parallel_threads: int = 5,
                          progress_callback: Optional[Callable[[int, int, float], None]] = None) -> List[str]:
        """
        Generate context for multiple chunks in parallel.
        
        Args:
            doc: Full document content
            chunks: List of chunk contents
            parallel_threads: Number of parallel threads
            progress_callback: Optional callback for progress updates
            
        Returns:
            List of context strings
        """
        contexts = [""] * len(chunks)
        
        def process_chunk(index: int, chunk: str) -> Tuple[int, str]:
            context, _ = self.situate_context(doc, chunk)
            return index, context
        
        with ThreadPoolExecutor(max_workers=parallel_threads) as executor:
            futures = [executor.submit(process_chunk, i, chunk) for i, chunk in enumerate(chunks)]
            
            completed = 0
            for future in as_completed(futures):
                index, context = future.result()
                contexts[index] = context
                completed += 1
                
                if progress_callback:
                    progress_callback(completed, len(chunks), completed / len(chunks))
        
        return contexts
    
    def contextualize_document_chunks(self, 
                                    doc_content: str, 
                                    chunks: List[Dict[str, Any]],
                                    parallel_threads: int = 5,
                                    progress_callback: Optional[Callable[[int, int, float], None]] = None) -> List[Dict[str, Any]]:
        """
        Contextualize document chunks with enhanced metadata.
        
        Args:
            doc_content: Full document content
            chunks: List of chunk dictionaries with 'content' and 'metadata'
            parallel_threads: Number of parallel threads
            progress_callback: Optional callback for progress updates
            
        Returns:
            List of enhanced chunk dictionaries
        """
        # Extract chunk contents
        chunk_contents = [chunk['content'] for chunk in chunks]
        
        # Generate contexts
        contexts = self.batch_contextualize(
            doc_content, 
            chunk_contents, 
            parallel_threads, 
            progress_callback
        )
        
        # Enhance chunks with contexts
        enhanced_chunks = []
        for i, (chunk, context) in enumerate(zip(chunks, contexts)):
            enhanced_chunk = chunk.copy()
            
            # Store original content
            enhanced_chunk['metadata']['original_content'] = chunk['content']
            
            # Create enhanced content with context
            if context:
                enhanced_content = f"Context: {context}\n\nContent: {chunk['content']}"
                enhanced_chunk['content'] = enhanced_content
                enhanced_chunk['metadata']['context'] = context
                enhanced_chunk['metadata']['contextualized'] = True
            else:
                enhanced_chunk['metadata']['contextualized'] = False
                enhanced_chunk['metadata']['context'] = ""
            
            enhanced_chunks.append(enhanced_chunk)
        
        return enhanced_chunks
    
    def get_token_usage_summary(self) -> Dict[str, Any]:
        """Get token usage summary."""
        with self.token_lock:
            return {
                'input_tokens': self.token_counts['input'],
                'output_tokens': self.token_counts['output'],
                'total_tokens': self.token_counts['input'] + self.token_counts['output'],
                'cache_reads': self.token_counts['cache_read'],
                'cache_creations': self.token_counts['cache_creation'],
                'model': self.model
            }
    
    def print_usage_summary(self):
        """Print token usage summary."""
        summary = self.get_token_usage_summary()
        print(f"\n🤖 OpenAI Contextualizer Usage Summary:")
        print(f"   Model: {summary['model']}")
        print(f"   Input tokens: {summary['input_tokens']:,}")
        print(f"   Output tokens: {summary['output_tokens']:,}")
        print(f"   Total tokens: {summary['total_tokens']:,}")
        print(f"   Cache reads: {summary['cache_reads']}")
        print(f"   Cache creations: {summary['cache_creations']}")


class ContextualizerFactory:
    """Factory for creating contextualizers based on configuration."""
    
    @staticmethod
    def create_anthropic_contextualizer(**kwargs) -> AnthropicContextualizer:
        """Create an Anthropic contextualizer."""
        return AnthropicContextualizer(**kwargs)
    
    @staticmethod
    def create_openai_contextualizer(**kwargs) -> OpenAIContextualizer:
        """Create an OpenAI contextualizer."""
        return OpenAIContextualizer(**kwargs)
    
    @staticmethod
    def create_from_config(config: Dict[str, Any]) -> Any:
        """Create contextualizer from configuration."""
        provider = config.get('llm_provider', 'anthropic')
        model = config.get('context_generation_model', 'gpt-4o')
        
        if provider.lower() == 'anthropic':
            return AnthropicContextualizer(
                model=model,
                max_tokens=config.get('max_context_length', 1000),
                temperature=0.0
            )
        elif provider.lower() == 'openai':
            return OpenAIContextualizer(
                model=model,
                max_tokens=config.get('max_context_length', 1000),
                temperature=0.0
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")


def test_contextualizer():
    """Test the contextualizer with a simple example."""
    try:
        # Test with OpenAI
        print("Testing OpenAI contextualizer...")
        openai_contextualizer = OpenAIContextualizer()
        
        doc = "This is a test document about machine learning. It contains information about neural networks, deep learning, and artificial intelligence."
        chunk = "neural networks"
        
        context, usage = openai_contextualizer.situate_context(doc, chunk)
        print(f"Context: {context}")
        print(f"Usage: {usage}")
        
        openai_contextualizer.print_usage_summary()
        
    except Exception as e:
        print(f"OpenAI test failed: {e}")
    
    try:
        # Test with Anthropic
        print("\nTesting Anthropic contextualizer...")
        anthropic_contextualizer = AnthropicContextualizer()
        
        doc = "This is a test document about machine learning. It contains information about neural networks, deep learning, and artificial intelligence."
        chunk = "neural networks"
        
        context, usage = anthropic_contextualizer.situate_context(doc, chunk)
        print(f"Context: {context}")
        print(f"Usage: {usage}")
        
        anthropic_contextualizer.print_usage_summary()
        
    except Exception as e:
        print(f"Anthropic test failed: {e}")


if __name__ == "__main__":
    test_contextualizer()