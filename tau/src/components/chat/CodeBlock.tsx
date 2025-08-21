/**
 * Code Block Component
 * Renders syntax-highlighted code blocks with copy functionality
 */

import React, { useState } from 'react';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus, oneLight } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { DocumentDuplicateIcon, CheckIcon } from '@heroicons/react/24/outline';
import { clsx } from 'clsx';

interface CodeBlockProps {
  code: string;
  language?: string;
  theme?: 'dark' | 'light';
  showLineNumbers?: boolean;
  className?: string;
}

const CodeBlock: React.FC<CodeBlockProps> = ({ 
  code, 
  language = 'text', 
  theme = 'light',
  showLineNumbers = false,
  className 
}) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy code:', err);
      // Fallback for older browsers
      const textArea = document.createElement('textarea');
      textArea.value = code;
      document.body.appendChild(textArea);
      textArea.select();
      try {
        document.execCommand('copy');
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      } catch (fallbackErr) {
        console.error('Fallback copy failed:', fallbackErr);
      }
      document.body.removeChild(textArea);
    }
  };

  const shouldShowLineNumbers = showLineNumbers || code.split('\n').length > 5;

  return (
    <div className={clsx('relative group my-4', className)}>
      {/* Header with language and copy button */}
      <div className="flex items-center justify-between bg-gray-800 text-gray-200 px-4 py-2 rounded-t-lg text-sm">
        <span className="font-medium capitalize">
          {language === 'text' ? 'Code' : language}
        </span>
        <button
          onClick={handleCopy}
          className="flex items-center gap-1 px-2 py-1 text-gray-300 hover:text-white hover:bg-gray-700 rounded transition-colors duration-200"
          title="Copy code"
        >
          {copied ? (
            <>
              <CheckIcon className="w-4 h-4" />
              <span className="text-xs">Copied!</span>
            </>
          ) : (
            <>
              <DocumentDuplicateIcon className="w-4 h-4" />
              <span className="text-xs">Copy</span>
            </>
          )}
        </button>
      </div>

      {/* Code content */}
      <SyntaxHighlighter
        language={language}
        style={theme === 'dark' ? vscDarkPlus : oneLight}
        customStyle={{
          margin: 0,
          borderRadius: '0 0 0.5rem 0.5rem',
          fontSize: '0.875rem',
          lineHeight: '1.5',
          border: 'none',
          background: theme === 'dark' ? '#1e1e1e' : '#f8f9fa',
        }}
        showLineNumbers={shouldShowLineNumbers}
        wrapLines={true}
        wrapLongLines={true}
        lineNumberStyle={{
          minWidth: '3em',
          paddingRight: '1em',
          color: theme === 'dark' ? '#6e7681' : '#656d76',
          borderRight: `1px solid ${theme === 'dark' ? '#30363d' : '#d1d9e0'}`,
          marginRight: '1em',
        }}
      >
        {code}
      </SyntaxHighlighter>
    </div>
  );
};

export default CodeBlock;
