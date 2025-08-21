/**
 * Message Content Parser
 * Parses message content to render text, code blocks, and inline code
 */

import React from 'react';
import { clsx } from 'clsx';
import CodeBlock from './CodeBlock';
import { extractCodeBlocks } from '@/utils/codeDetection';

interface MessageContentProps {
  content: string;
  isHuman?: boolean;
  isWorkingMessage?: boolean;
  className?: string;
}

const MessageContent: React.FC<MessageContentProps> = ({ 
  content, 
  isHuman = false,
  isWorkingMessage = false,
  className 
}) => {
  // Parse content for code blocks and inline code
  const contentParts = extractCodeBlocks(content);

  if (contentParts.length === 0) {
    return (
      <div className={clsx('leading-relaxed whitespace-pre-wrap', className)}>
        {content || <em className="opacity-70">No content</em>}
      </div>
    );
  }

  return (
    <div className={clsx('leading-relaxed', className)}>
      {contentParts.map((part) => {
        switch (part.type) {
          case 'code':
            return (
              <CodeBlock
                key={`code-${part.index}`}
                code={part.content}
                language={part.language}
                theme={isHuman ? 'dark' : 'light'}
                className="my-3"
              />
            );
          
          case 'inline':
            return (
              <code
                key={`inline-${part.index}`}
                className={clsx(
                  'px-1.5 py-0.5 rounded text-sm font-mono',
                  isHuman 
                    ? 'bg-blue-400 bg-opacity-30 text-blue-100' 
                    : 'bg-gray-200 text-gray-800',
                  isWorkingMessage && 'text-xs'
                )}
              >
                {part.content}
              </code>
            );
          
          case 'text':
          default:
            return (
              <span
                key={`text-${part.index}`}
                className="whitespace-pre-wrap break-words"
              >
                {part.content}
              </span>
            );
        }
      })}
    </div>
  );
};

export default MessageContent;
