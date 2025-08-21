/**
 * Simple Chat Interface Component
 * Main chat interface using LangGraph integration with message bubbles
 */

'use client';

import React, { useState, useRef, useEffect, useCallback, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  PaperAirplaneIcon, 
  StopIcon,
  ArrowPathIcon,
  TrashIcon,
  ExclamationTriangleIcon,
  ChevronDownIcon
} from '@heroicons/react/24/outline';
import { clsx } from 'clsx';
import MessageBubble from './MessageBubble';
import ThinkingIndicator from './ThinkingIndicator';
import useLangGraphChat from '@/hooks/useLangGraphChat';

interface SimpleChatInterfaceProps {
  initialThreadId?: string;
  onThreadIdChange?: (threadId: string) => void;
  onAgentChange?: (agentName: string, isThinking: boolean) => void;
  className?: string;
  placeholder?: string;
  showTimestamps?: boolean;
  maxHeight?: string;
}

const SimpleChatInterface: React.FC<SimpleChatInterfaceProps> = ({
  initialThreadId,
  onThreadIdChange,
  onAgentChange,
  className,
  placeholder = "Ask me anything about the system requirements...",
  showTimestamps = true,
  maxHeight = "500px"
}) => {
  const [inputValue, setInputValue] = useState('');
  const [isComposing, setIsComposing] = useState(false);
  const [isUserScrolling, setIsUserScrolling] = useState(false);
  const [shouldAutoScroll, setShouldAutoScroll] = useState(true);
  const [lastSeenMessageCount, setLastSeenMessageCount] = useState(0);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const messagesContainerRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const lastLoggedCount = useRef(0);
  const lastLoggedThreadId = useRef<string | null>(null);
  const mountedRef = useRef(false);

  // Track component mount state for Fast Refresh resilience
  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  // Use our custom LangGraph hook
  const {
    messages,
    isLoading,
    error,
    threadId,
    sendMessage,
    stop,
    clearMessages,
    retry
  } = useLangGraphChat({
    threadId: initialThreadId,
    onThreadId: onThreadIdChange,
    reconnectOnMount: true,
  });

  // Debug logging (prevent infinite loops and Fast Refresh issues)
  useEffect(() => {
    if (!mountedRef.current) return;
    
    if (lastLoggedCount.current !== messages.length || lastLoggedThreadId.current !== threadId) {
      console.log('Messages updated:', messages.length, 'threadId:', threadId);
      lastLoggedCount.current = messages.length;
      lastLoggedThreadId.current = threadId;
    }
  }, [messages.length, threadId]);

  // Check if user is near bottom of chat
  const checkScrollPosition = useCallback(() => {
    if (!mountedRef.current) return;
    
    const container = messagesContainerRef.current;
    if (!container) return;

    const { scrollTop, scrollHeight, clientHeight } = container;
    const distanceFromBottom = scrollHeight - scrollTop - clientHeight;
    
    // If user is within 100px of bottom, enable auto-scroll
    const nearBottom = distanceFromBottom < 100;
    
    // Use refs to avoid triggering re-renders
    if (nearBottom !== shouldAutoScroll) {
      setShouldAutoScroll(nearBottom);
    }
    
    // If user scrolled up significantly, mark as user scrolling
    const userScrolling = distanceFromBottom > 100;
    if (userScrolling !== isUserScrolling) {
      setIsUserScrolling(userScrolling);
    }
  }, [shouldAutoScroll, isUserScrolling]);

  // Scroll to bottom only when new messages arrive and user is at bottom
  useEffect(() => {
    if (!mountedRef.current) return;
    
    // Only auto-scroll for new messages, not when loading starts
    if (!isLoading && messages.length > 0 && shouldAutoScroll && !isUserScrolling) {
      messagesEndRef.current?.scrollIntoView({ 
        behavior: 'smooth',
        block: 'end'
      });
    }
  }, [messages.length, isLoading, shouldAutoScroll, isUserScrolling]);

  // Update last seen message count when user is at bottom (separate effect to prevent loops)
  useEffect(() => {
    if (!mountedRef.current) return;
    
    if (shouldAutoScroll) {
      setLastSeenMessageCount(prev => {
        // Only update if it's actually different
        if (prev !== messages.length) {
          return messages.length;
        }
        return prev;
      });
    }
  }, [shouldAutoScroll, messages.length]);

  // Reset scroll behavior when user sends a new message
  const handleUserSentMessage = useCallback(() => {
    setShouldAutoScroll(true);
    setIsUserScrolling(false);
    // Scroll immediately when user sends message
    setTimeout(() => {
      messagesEndRef.current?.scrollIntoView({ 
        behavior: 'smooth',
        block: 'end'
      });
    }, 100);
  }, []);

  // Track agent changes from messages (memoize to prevent excessive calls)
  const latestAgentName = useMemo(() => {
    const latestAIMessage = messages
      .filter(msg => msg.type === 'ai' && msg.name)
      .slice(-1)[0];
    
    return latestAIMessage?.name || null;
  }, [messages]);

  useEffect(() => {
    if (!onAgentChange || !mountedRef.current) return;

    if (isLoading) {
      if (latestAgentName) {
        // Map agent names to user-friendly display names
        const agentDisplayName = latestAgentName
          .replace('_', ' ')
          .replace(/([A-Z])/g, ' $1')
          .trim()
          .replace(/\s+/g, ' ');
        
        onAgentChange(agentDisplayName, true);
      } else {
        // If we're loading but don't have an agent name yet, show supervisor
        onAgentChange('Assistant', true);
      }
    } else {
      // When not loading (stream ended), always reset to Assistant
      onAgentChange('Assistant', false);
    }
  }, [latestAgentName, isLoading, onAgentChange]);

  // Handle form submission
  const handleSubmit = useCallback((e: React.FormEvent) => {
    e.preventDefault();
    
    if (!inputValue.trim() || isLoading || isComposing) return;
    
    const message = inputValue.trim();
    setInputValue('');
    sendMessage(message);
    
    // Reset scroll behavior when user sends message
    handleUserSentMessage();
    
    // Focus input after sending
    setTimeout(() => inputRef.current?.focus(), 100);
  }, [inputValue, isLoading, isComposing, sendMessage, handleUserSentMessage]);

  // Handle input changes
  const handleInputChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    setInputValue(e.target.value);
  }, []);

  // Handle keyboard shortcuts
  const handleKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey && !isComposing) {
      e.preventDefault();
      handleSubmit(e);
    }
    if (e.key === 'Escape' && isLoading) {
      stop();
    }
  }, [handleSubmit, isComposing, isLoading, stop]);

  // Handle composition events for IME
  const handleCompositionStart = useCallback(() => {
    setIsComposing(true);
  }, []);

  const handleCompositionEnd = useCallback(() => {
    setIsComposing(false);
  }, []);

  return (
    <div className={clsx('flex flex-col bg-white rounded-lg border border-gray-200 shadow-sm relative', className)}>
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-gray-100 bg-gray-50 rounded-t-lg">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 bg-green-400 rounded-full animate-pulse"></div>
            <h3 className="font-medium text-gray-900">
              Chat Assistant
            </h3>
          </div>
          {threadId && (
            <span className="text-xs text-gray-500 font-mono bg-gray-100 px-2 py-1 rounded">
              {threadId.slice(0, 8)}...
            </span>
          )}
        </div>
        
        {/* Action buttons */}
        <div className="flex items-center gap-2">
          {error && (
            <button
              onClick={retry}
              className="p-1.5 text-amber-600 hover:text-amber-700 hover:bg-amber-50 rounded-md transition-colors"
              title="Retry last message"
            >
              <ArrowPathIcon className="w-4 h-4" />
            </button>
          )}
          
          {messages.length > 0 && (
            <button
              onClick={() => {
                console.log('Clear button clicked');
                clearMessages();
              }}
              className="p-1.5 text-gray-500 hover:text-gray-700 hover:bg-gray-100 rounded-md transition-colors"
              title="Clear conversation"
            >
              <TrashIcon className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>

      {/* Messages Area */}
      <div 
        ref={messagesContainerRef}
        className="flex-1 overflow-y-auto p-4 space-y-1"
        style={{ maxHeight }}
        onScroll={checkScrollPosition}
      >
        <AnimatePresence mode="popLayout">
          {messages.length === 0 && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="text-center py-8 text-gray-500"
            >
              <div className="text-4xl mb-2">💬</div>
              <p className="text-sm">Start a conversation!</p>
              <p className="text-xs mt-1 text-gray-400">
                Ask about system requirements, testing, or anything else.
              </p>
            </motion.div>
          )}
          
          {messages.map((message, index) => (
            <MessageBubble
              key={message.id}
              message={message}
              isLatest={index === messages.length - 1}
              showTimestamp={showTimestamps}
            />
          ))}
          
          {/* Thinking indicator */}
          {isLoading && (
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.9 }}
              className="flex justify-start"
            >
              <ThinkingIndicator />
            </motion.div>
          )}
        </AnimatePresence>
        
        {/* Scroll anchor */}
        <div ref={messagesEndRef} />
      </div>

      {/* Scroll to bottom button */}
      <AnimatePresence>
        {!shouldAutoScroll && messages.length > 0 && (
          <motion.div
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
            className="absolute bottom-20 right-6 z-10"
          >
            <button
              onClick={() => {
                setShouldAutoScroll(true);
                setIsUserScrolling(false);
                setLastSeenMessageCount(messages.length);
                messagesEndRef.current?.scrollIntoView({ 
                  behavior: 'smooth',
                  block: 'end'
                });
              }}
              className="p-2 bg-blue-500 hover:bg-blue-600 text-white rounded-full shadow-lg transition-all duration-200 flex items-center gap-1 text-sm"
              title="Scroll to bottom"
            >
              <ChevronDownIcon className="w-4 h-4" />
              {messages.length > lastSeenMessageCount && (
                <span className="bg-red-500 text-white text-xs rounded-full px-1.5 py-0.5 min-w-[1.25rem] h-5 flex items-center justify-center">
                  {messages.length - lastSeenMessageCount}
                </span>
              )}
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Error Display */}
      {error && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
          className="mx-4 mb-2 p-3 bg-red-50 border border-red-200 rounded-lg flex items-center gap-2 text-sm text-red-700"
        >
          <ExclamationTriangleIcon className="w-4 h-4 flex-shrink-0" />
          <span className="flex-1">{error}</span>
          <button
            onClick={() => window.location.reload()}
            className="text-red-600 hover:text-red-800 font-medium"
          >
            Reload
          </button>
        </motion.div>
      )}

      {/* Input Area */}
      <div className="border-t border-gray-100 p-4 bg-gray-50 rounded-b-lg">
        <form onSubmit={handleSubmit} className="flex gap-3">
          <div className="flex-1 relative">
            <input
              ref={inputRef}
              type="text"
              value={inputValue}
              onChange={handleInputChange}
              onKeyDown={handleKeyDown}
              onCompositionStart={handleCompositionStart}
              onCompositionEnd={handleCompositionEnd}
              placeholder={isLoading ? "Thinking..." : placeholder}
              disabled={isLoading}
              className={clsx(
                'w-full px-4 py-3 pr-12 rounded-lg border border-gray-200',
                'focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'disabled:bg-gray-100 disabled:text-gray-500 disabled:cursor-not-allowed',
                'transition-all duration-200'
              )}
              autoComplete="off"
              spellCheck="true"
            />
            
            {/* Character count for long messages */}
            {inputValue.length > 100 && (
              <div className="absolute right-3 top-1/2 transform -translate-y-1/2 text-xs text-gray-400">
                {inputValue.length}
              </div>
            )}
          </div>
          
          {/* Submit/Stop Button */}
          <button
            type={isLoading ? 'button' : 'submit'}
            onClick={isLoading ? stop : undefined}
            disabled={!isLoading && (!inputValue.trim() || isComposing)}
            className={clsx(
              'px-4 py-3 rounded-lg font-medium transition-all duration-200',
              'flex items-center justify-center min-w-[50px]',
              isLoading
                ? 'bg-red-500 hover:bg-red-600 text-white'
                : inputValue.trim() && !isComposing
                  ? 'bg-blue-500 hover:bg-blue-600 text-white shadow-md hover:shadow-lg'
                  : 'bg-gray-200 text-gray-400 cursor-not-allowed'
            )}
            title={isLoading ? 'Stop generation' : 'Send message (Enter)'}
          >
            {isLoading ? (
              <StopIcon className="w-5 h-5" />
            ) : (
              <PaperAirplaneIcon className="w-5 h-5" />
            )}
          </button>
        </form>
        
        {/* Hints */}
        <div className="flex items-center justify-between mt-2 text-xs text-gray-400">
          <span>Press Enter to send, Escape to stop</span>
          {isLoading && (
            <span className="flex items-center gap-1">
              <div className="w-2 h-2 bg-blue-400 rounded-full animate-pulse"></div>
              Generating response...
            </span>
          )}
        </div>
      </div>
    </div>
  );
};

export default SimpleChatInterface;
