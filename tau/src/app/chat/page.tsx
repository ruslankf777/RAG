/**
 * Chat Page
 * Demonstrates the LangGraph chat integration with message bubbles
 */

'use client';

import React, { useState, useCallback } from 'react';
import { motion } from 'framer-motion';
import { ChatBubbleLeftRightIcon, ArrowLeftIcon } from '@heroicons/react/24/outline';
import { useRouter } from 'next/navigation';
import SimpleChatInterface from '@/components/chat/SimpleChatInterface';

export default function ChatPage() {
  const [currentThreadId, setCurrentThreadId] = useState<string | null>(null);
  const router = useRouter();

  const handleThreadIdChange = useCallback((newThreadId: string) => {
    console.log('Parent received new thread ID:', newThreadId);
    setCurrentThreadId(newThreadId);
    // Update URL to include thread ID for persistence
    const url = new URL(window.location.href);
    url.searchParams.set('threadId', newThreadId);
    window.history.pushState({}, '', url.toString());
  }, []);

  const goBack = () => {
    router.back();
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <div className="flex items-center gap-4 mb-6">
            <button
              onClick={goBack}
              className="p-2 hover:bg-gray-200 rounded-lg transition-colors"
              title="Go back"
            >
              <ArrowLeftIcon className="w-5 h-5 text-gray-600" />
            </button>
            
            <div className="flex items-center gap-3">
              <div className="p-3 bg-blue-500 rounded-xl text-white">
                <ChatBubbleLeftRightIcon className="w-6 h-6" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">
                  TAU Chat Assistant
                </h1>
                <p className="text-gray-600 text-sm">
                  Powered by LangGraph • Ask about requirements, testing, and more
                </p>
              </div>
            </div>
          </div>

          {/* Thread Info */}
          {currentThreadId && (
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="bg-white rounded-lg p-4 border border-gray-200 shadow-sm"
            >
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-medium text-gray-900 mb-1">
                    Active Conversation
                  </h3>
                  <p className="text-sm text-gray-500">
                    Thread ID: <code className="bg-gray-100 px-2 py-1 rounded text-xs font-mono">{currentThreadId}</code>
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
                  <span className="text-sm text-gray-600">Connected</span>
                </div>
              </div>
            </motion.div>
          )}
        </motion.div>

        {/* Chat Interface */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="max-w-4xl mx-auto"
        >
          <SimpleChatInterface
            initialThreadId={undefined}
            onThreadIdChange={handleThreadIdChange}
            maxHeight="600px"
            showTimestamps={true}
            placeholder="Ask me about system requirements, test planning, or anything else..."
            className="shadow-lg"
          />
        </motion.div>

        {/* Features Info */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="max-w-4xl mx-auto mt-8"
        >
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {[
              {
                icon: '💬',
                title: 'Real-time Streaming',
                description: 'Messages stream in real-time using LangGraph SDK'
              },
              {
                icon: '🔧',
                title: 'Tool Integration',
                description: 'See when the assistant uses tools and their results'
              },
              {
                icon: '🎨',
                title: 'Beautiful UI',
                description: 'Modern message bubbles with smooth animations'
              }
            ].map((feature, index) => (
              <div
                key={index}
                className="bg-white rounded-lg p-6 border border-gray-200 shadow-sm text-center"
              >
                <div className="text-3xl mb-3">{feature.icon}</div>
                <h3 className="font-medium text-gray-900 mb-2">{feature.title}</h3>
                <p className="text-sm text-gray-600">{feature.description}</p>
              </div>
            ))}
          </div>
        </motion.div>

        {/* Demo Examples */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          className="max-w-4xl mx-auto mt-8"
        >
          <div className="bg-white rounded-lg p-6 border border-gray-200 shadow-sm">
            <h3 className="font-medium text-gray-900 mb-4">Try these example questions:</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {[
                "What requirements do we have?",
                "Create test cases for user authentication",
                "Analyze the security requirements",
                "What are the performance requirements?",
                "Help me with test planning",
                "Explain the database requirements"
              ].map((example, index) => (
                <button
                  key={index}
                  onClick={() => {
                    // This would ideally trigger the chat interface to send this message
                    // For now, it's just a visual example
                  }}
                  className="text-left p-3 bg-gray-50 hover:bg-gray-100 rounded-lg transition-colors text-sm text-gray-700 border border-gray-200"
                >
                  &quot;{example}&quot;
                </button>
              ))}
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
