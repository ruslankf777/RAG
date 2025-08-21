/**
 * Message Bubble Component
 * Displays individual chat messages with different styles for different types
 */

import React from 'react';
import { clsx } from 'clsx';
import { motion } from 'framer-motion';
import { 
  UserIcon, 
  CpuChipIcon, 
  WrenchIcon,
  CheckCircleIcon,
  ExclamationTriangleIcon
} from '@heroicons/react/24/outline';
import type { ChatMessage } from '@/lib/chat-service';
import MessageContent from './MessageContent';

interface MessageBubbleProps {
  message: ChatMessage;
  isLatest?: boolean;
  showTimestamp?: boolean;
}

const MessageBubble = React.forwardRef<HTMLDivElement, MessageBubbleProps>(({ 
  message, 
  isLatest = false,
  showTimestamp = false 
}, ref) => {
  const isHuman = message.type === 'human';
  const isAI = message.type === 'ai';
  const isTool = message.type === 'tool';
  const isWorkingMessage = !isHuman && !isAI; // Tool calls, system messages, etc.

  // Get appropriate icon for message type
  const getMessageIcon = () => {
    const iconSize = isWorkingMessage ? "w-3 h-3" : "w-4 h-4";
    if (isHuman) return <UserIcon className={iconSize} />;
    if (isTool) return <WrenchIcon className={iconSize} />;
    return <CpuChipIcon className={iconSize} />;
  };

  // Get message type label
  const getMessageTypeLabel = () => {
    if (isHuman) return 'You';
    if (isTool) return message.name || 'Tool';
    return message.name || 'Assistant';
  };

  // Format timestamp
  const formatTime = (timestamp?: Date) => {
    if (!timestamp) return '';
    return new Intl.DateTimeFormat('en-US', {
      hour: 'numeric',
      minute: '2-digit',
      hour12: true
    }).format(timestamp);
  };

  // Check if message has tool calls
  const hasToolCalls = message.tool_calls && message.tool_calls.length > 0;

  // Check if message is successful tool result
  const isSuccessfulTool = isTool && !message.content.toLowerCase().includes('error');

  return (
    <motion.div
      ref={ref}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className={clsx(
        'flex w-full',
        // Reduced spacing for working messages to make them feel more temporary
        isWorkingMessage ? 'mb-2' : 'mb-4',
        isHuman ? 'justify-end' : 'justify-start'
      )}
    >
      <div
        className={clsx(
          'relative',
          // Make working messages smaller
          isWorkingMessage ? 'max-w-[60%] sm:max-w-[50%]' : 'max-w-[85%] sm:max-w-[70%]',
          isHuman ? 'order-2' : 'order-1'
        )}
      >
        {/* Message Header */}
        <div className={clsx(
          'flex items-center gap-2 mb-1',
          // Smaller text for working messages
          isWorkingMessage ? 'text-xs' : 'text-xs',
          'text-gray-500',
          isHuman ? 'justify-end' : 'justify-start'
        )}>
          {!isHuman && (
            <div className="flex items-center gap-1">
              {getMessageIcon()}
              <span className={clsx(
                'font-medium',
                isWorkingMessage && 'text-xs opacity-80'
              )}>
                {getMessageTypeLabel()}
              </span>
            </div>
          )}
          {showTimestamp && (
            <span className={clsx(
              'text-gray-400',
              isWorkingMessage && 'text-xs'
            )}>
              {formatTime(message.timestamp)}
            </span>
          )}
        </div>

        {/* Message Bubble */}
        <div
          className={clsx(
            'relative rounded-2xl shadow-sm border border-opacity-20',
            // Different padding and styling for working messages
            isWorkingMessage ? 'px-3 py-2' : 'px-4 py-3',
            // Human messages (right side)
            isHuman && [
              'bg-gradient-to-br from-blue-500 to-blue-600',
              'text-white border-blue-300',
              'rounded-br-md', // Less rounded bottom-right corner
            ],
            // AI messages (left side)
            isAI && [
              'bg-gradient-to-br from-gray-50 to-gray-100',
              'text-gray-800 border-gray-200',
              'rounded-bl-md', // Less rounded bottom-left corner
            ],
            // Tool messages - smaller and more subtle
            isTool && [
              isSuccessfulTool 
                ? 'bg-gradient-to-br from-green-50 to-green-100 border-green-200 text-green-700'
                : 'bg-gradient-to-br from-yellow-50 to-yellow-100 border-yellow-200 text-yellow-700',
              // Make working messages more subtle
              isWorkingMessage && 'opacity-85 scale-95'
            ],
            // Latest message animation
            isLatest && 'animate-pulse-once'
          )}
        >
          {/* Tool Call Indicator */}
          {hasToolCalls && (
            <div className={clsx(
              'mb-2 flex items-center gap-2 opacity-70',
              isWorkingMessage ? 'text-xs' : 'text-xs'
            )}>
              <WrenchIcon className={isWorkingMessage ? "w-2.5 h-2.5" : "w-3 h-3"} />
              <span>Using tools: {message.tool_calls?.map(tc => tc.name).join(', ')}</span>
            </div>
          )}

          {/* Tool Result Status */}
          {isTool && (
            <div className={clsx(
              'mb-2 flex items-center gap-2',
              isWorkingMessage ? 'text-xs' : 'text-xs'
            )}>
              {isSuccessfulTool ? (
                <CheckCircleIcon className={isWorkingMessage ? "w-2.5 h-2.5 text-green-600" : "w-3 h-3 text-green-600"} />
              ) : (
                <ExclamationTriangleIcon className={isWorkingMessage ? "w-2.5 h-2.5 text-yellow-600" : "w-3 h-3 text-yellow-600"} />
              )}
              <span className={clsx(
                'font-medium',
                isWorkingMessage && 'text-xs opacity-90'
              )}>
                {isSuccessfulTool ? 'Success' : 'Warning'}
              </span>
            </div>
          )}

          {/* Message Content */}
          <MessageContent
            content={message.content || ''}
            isHuman={isHuman}
            isWorkingMessage={isWorkingMessage}
            className={clsx(
              // Smaller text for working messages
              isWorkingMessage ? 'text-xs' : 'text-sm'
            )}
          />

          {/* Token Usage (for AI messages) */}
          {isAI && message.usage_metadata && (
            <div className="mt-2 pt-2 border-t border-gray-200 border-opacity-30 text-xs opacity-70">
              <span>
                {message.usage_metadata.total_tokens} tokens 
                ({message.usage_metadata.input_tokens} in, {message.usage_metadata.output_tokens} out)
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Avatar */}
      <div
        className={clsx(
          'flex-shrink-0 rounded-full flex items-center justify-center text-xs font-medium',
          'shadow-sm border border-opacity-20',
          // Smaller avatars for working messages
          isWorkingMessage ? 'w-6 h-6' : 'w-8 h-8',
          isHuman ? 'order-1 mr-3' : 'order-2 ml-3',
          isHuman && 'bg-blue-500 text-white border-blue-300',
          isAI && 'bg-gray-600 text-white border-gray-300',
          isTool && (isSuccessfulTool 
            ? 'bg-green-500 text-white border-green-300'
            : 'bg-yellow-500 text-white border-yellow-300'
          ),
          // Make working message avatars more subtle
          isWorkingMessage && 'opacity-80'
        )}
      >
        {getMessageIcon()}
      </div>
    </motion.div>
  );
});

MessageBubble.displayName = 'MessageBubble';

export default MessageBubble;
