/**
 * Custom React Hook for LangGraph Chat Integration
 * Based on LangGraph SDK useStream hook patterns
 */

import { useState, useCallback, useRef, useEffect } from 'react';
import { useStream } from '@langchain/langgraph-sdk/react';
import type { Message } from '@langchain/langgraph-sdk';
import type { ChatMessage } from '@/lib/chat-service';

interface UseLangGraphChatOptions {
  apiUrl?: string;
  assistantId?: string;
  threadId?: string;
  onThreadId?: (threadId: string) => void;
  reconnectOnMount?: boolean;
  initialMessages?: ChatMessage[];
}

interface UseLangGraphChatReturn {
  messages: ChatMessage[];
  isLoading: boolean;
  error: string | null;
  threadId: string | null;
  sendMessage: (content: string) => void;
  stop: () => void;
  clearMessages: () => void;
  retry: () => void;
}

export function useLangGraphChat({
  apiUrl = process.env.LANGGRAPH_API_URL || 'http://localhost:2024',
  assistantId = 'qa_test_assistant',
  threadId,
  onThreadId,
  reconnectOnMount = true,
  initialMessages = [],
}: UseLangGraphChatOptions = {}): UseLangGraphChatReturn {
  const [error, setError] = useState<string | null>(null);
  const [currentThreadId, setCurrentThreadId] = useState<string | null>(threadId || null);
  const [isClearing, setIsClearing] = useState(false);
  const lastMessageRef = useRef<string>('');
  const threadIdRef = useRef<string | null>(threadId || null);
  const onThreadIdRef = useRef(onThreadId);
  const mountedRef = useRef(false);

  // Track component mount state for Fast Refresh resilience
  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  // Update the ref when callback changes
  useEffect(() => {
    if (mountedRef.current) {
      onThreadIdRef.current = onThreadId;
    }
  }, [onThreadId]);

  // Use LangGraph SDK's useStream hook
  const stream = useStream<{ messages: Message[] }>({
    apiUrl,
    assistantId,
    threadId: currentThreadId,
    onThreadId: (newThreadId: string) => {
      console.log('Stream onThreadId called with:', newThreadId);
      
      // Only update if it's actually different
      if (threadIdRef.current !== newThreadId) {
        threadIdRef.current = newThreadId;
        setCurrentThreadId(newThreadId);
        onThreadIdRef.current?.(newThreadId);
      }
    },
    messagesKey: 'messages',
    reconnectOnMount,
    onError: (error: unknown) => {
      console.error('LangGraph stream error:', error);
      const errorMessage = error instanceof Error ? error.message : 'An error occurred';
      setError(errorMessage);
    },
    onFinish: () => {
      console.log('Stream finished');
      setError(null);
    },
  });

  // Transform LangGraph messages to our ChatMessage format
  const messages: ChatMessage[] = stream.messages.map((msg, index) => {
    const msgExtended = msg as Message & {
      tool_calls?: Array<{ id: string; name: string; args: Record<string, unknown>; type: string }>;
      tool_call_id?: string;
      example?: boolean;
      usage_metadata?: { input_tokens: number; output_tokens: number; total_tokens: number };
    };
    
    return {
      id: msg.id || `msg-${index}`,
      type: msg.type as 'human' | 'ai' | 'tool',
      content: typeof msg.content === 'string' ? msg.content : JSON.stringify(msg.content),
      additional_kwargs: msg.additional_kwargs,
      response_metadata: msg.response_metadata,
      name: msg.name,
      tool_calls: msgExtended.tool_calls,
      tool_call_id: msgExtended.tool_call_id,
      timestamp: new Date(),
      example: msgExtended.example,
      usage_metadata: msgExtended.usage_metadata,
    };
  });

  // Simplified approach - no automatic caching to prevent infinite loops
  // Messages will be cached manually when needed

  // Simplified approach - use stream messages directly, fallback to initial messages
  const allMessages = isClearing ? [] : 
    (messages.length === 0 && initialMessages.length > 0) ? initialMessages : 
    messages;

  const sendMessage = useCallback((content: string) => {
    if (!content.trim()) return;
    
    console.log('Sending message:', content, 'threadId:', currentThreadId);
    
    setError(null);
    setIsClearing(false); // Ensure we're not in clearing state
    lastMessageRef.current = content;

    try {
      const newMessage = {
        type: 'human' as const,
        content: content.trim(),
        id: crypto.randomUUID(),
      };

      stream.submit(
        { messages: [newMessage] },
        {
          // Optimistic update - show user message immediately
          optimisticValues: (prev) => {
            const prevMessages = prev.messages || [];
            console.log('Optimistic update - prev messages:', prevMessages.length);
            return {
              ...prev,
              messages: [...prevMessages, newMessage],
            };
          },
        }
      );
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to send message';
      setError(errorMessage);
      console.error('Error sending message:', err);
    }
  }, [stream, currentThreadId]);

  const stop = useCallback(() => {
    try {
      stream.stop();
    } catch (err) {
      console.error('Error stopping stream:', err);
    }
  }, [stream]);

  const clearMessages = useCallback(() => {
    console.log('clearMessages called');
    
    // Set clearing state
    setIsClearing(true);
    
    // Clear error state
    setError(null);
    
    // Reset the last message reference
    lastMessageRef.current = '';
    
    try {
      // Stop any ongoing stream
      stream.stop();
    } catch (err) {
      console.warn('Error stopping stream during clear:', err);
    }
    
    // Create a new thread to effectively clear the chat history
    const newThreadId = crypto.randomUUID();
    threadIdRef.current = newThreadId;
    setCurrentThreadId(newThreadId);
    
    // Force a re-initialization by calling onThreadId with new thread ID
    onThreadIdRef.current?.(newThreadId);
    
    // Reset clearing state after a brief delay
    setTimeout(() => {
      setIsClearing(false);
    }, 100);
    
    console.log('Chat cleared, new thread created:', newThreadId);
  }, [stream]);

  const retry = useCallback(() => {
    if (lastMessageRef.current) {
      sendMessage(lastMessageRef.current);
    }
  }, [sendMessage]);

  // Handle thread ID changes (only accept external changes before we have an established thread)
  useEffect(() => {
    if (!mountedRef.current) return;
    
    // Only react to external thread ID changes if:
    // 1. We don't have a current thread established AND external threadId is provided
    // 2. OR external threadId is explicitly different and not null/undefined
    const externalThreadId = threadId || null;
    const currentId = threadIdRef.current;
    
    // If we don't have a thread yet and external provides one, use it
    if (!currentId && externalThreadId) {
      console.log('Using external thread ID:', threadId);
      threadIdRef.current = externalThreadId;
      setCurrentThreadId(externalThreadId);
    }
    // If external thread is explicitly different (not just null/undefined variations)
    else if (externalThreadId && externalThreadId !== currentId && currentId) {
      console.log('Thread ID changed externally:', threadId);
      threadIdRef.current = externalThreadId;
      setCurrentThreadId(externalThreadId);
    }
  }, [threadId]);

  return {
    messages: allMessages,
    isLoading: stream.isLoading,
    error,
    threadId: currentThreadId,
    sendMessage,
    stop,
    clearMessages,
    retry,
  };
}

export default useLangGraphChat;
