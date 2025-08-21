/**
 * Code Detection Utilities
 * Functions to detect and parse code blocks in text
 */

export const detectLanguage = (code: string): string => {
  // Simple heuristics for language detection
  if (code.includes('import ') && code.includes('from ')) return 'python';
  if (code.includes('interface ') || code.includes('const ') || code.includes('=>')) return 'typescript';
  if (code.includes('public class ') || code.includes('import java.')) return 'java';
  if (code.includes('SELECT ') || code.includes('FROM ')) return 'sql';
  if (code.includes('def ') && code.includes(':')) return 'python';
  if (code.includes('function ') || code.includes('var ')) return 'javascript';
  if (code.includes('<?php')) return 'php';
  if (code.includes('#include') || code.includes('int main')) return 'cpp';
  if (code.includes('package ') && code.includes('func ')) return 'go';
  if (code.includes('use ') && code.includes('fn ')) return 'rust';
  if (code.includes('<html') || code.includes('<div')) return 'html';
  if (code.includes('{') && code.includes('color:')) return 'css';
  if (code.includes('curl ') || code.includes('#!/bin/')) return 'bash';
  if (code.includes('docker ') || code.includes('FROM ')) return 'dockerfile';
  if (code.includes('apiVersion:') && code.includes('kind:')) return 'yaml';
  
  return 'text';
};

export const isCodeLikeContent = (content: string): boolean => {
  const codeIndicators = [
    /```[\s\S]*```/,                    // Markdown code blocks
    /`[^`]+`/,                          // Inline code
    /\bdef\s+\w+\s*\(/,                 // Python functions
    /\bfunction\s+\w+\s*\(/,            // JavaScript functions
    /\bclass\s+\w+/,                    // Class definitions
    /\bimport\s+[\w.]+/,                // Import statements
    /\bfrom\s+\w+\s+import/,            // Python imports
    /\bconst\s+\w+\s*=/,                // Constants
    /\blet\s+\w+\s*=/,                  // Variables
    /\bif\s*\([^)]*\)\s*{/,             // If statements
    /\bfor\s*\([^)]*\)\s*{/,            // For loops
    /\w+\.\w+\(/,                       // Method calls
    /^\s*[\w\-]+:\s*[\w\-\.\#\[\]]+/m,  // CSS properties
    /\b(SELECT|INSERT|UPDATE|DELETE)\b/i, // SQL keywords
  ];
  
  return codeIndicators.some(pattern => pattern.test(content));
};

export const extractCodeBlocks = (text: string): Array<{
  type: 'text' | 'code' | 'inline';
  content: string;
  language?: string;
  index: number;
}> => {
  const parts: Array<{
    type: 'text' | 'code' | 'inline';
    content: string;
    language?: string;
    index: number;
  }> = [];
  
  // Regex to match code blocks with optional language
  const codeBlockRegex = /```(\w+)?\n?([\s\S]*?)```/g;
  
  let lastIndex = 0;
  let match;
  let partIndex = 0;

  // Process code blocks first
  while ((match = codeBlockRegex.exec(text)) !== null) {
    const [fullMatch, language, code] = match;
    const beforeCode = text.slice(lastIndex, match.index);
    
    // Add text before code block (process inline code in it)
    if (beforeCode) {
      const inlineParts = extractInlineCode(beforeCode, partIndex);
      parts.push(...inlineParts);
      partIndex += inlineParts.length;
    }
    
    // Add code block
    parts.push({
      type: 'code',
      content: code.trim(),
      language: language || detectLanguage(code.trim()),
      index: partIndex++
    });
    
    lastIndex = match.index + fullMatch.length;
  }
  
  // Add remaining text after last code block
  const remainingText = text.slice(lastIndex);
  if (remainingText) {
    const inlineParts = extractInlineCode(remainingText, partIndex);
    parts.push(...inlineParts);
  }
  
  return parts;
};

export const extractInlineCode = (text: string, startIndex: number): Array<{
  type: 'text' | 'inline';
  content: string;
  index: number;
}> => {
  const parts: Array<{
    type: 'text' | 'inline';
    content: string;
    index: number;
  }> = [];
  
  const inlineCodeRegex = /`([^`]+)`/g;
  
  let lastIndex = 0;
  let match;
  let partIndex = startIndex;
  
  while ((match = inlineCodeRegex.exec(text)) !== null) {
    const [fullMatch, code] = match;
    
    // Add text before inline code
    if (match.index > lastIndex) {
      const beforeText = text.slice(lastIndex, match.index);
      if (beforeText.trim()) {
        parts.push({
          type: 'text',
          content: beforeText,
          index: partIndex++
        });
      }
    }
    
    // Add inline code
    parts.push({
      type: 'inline',
      content: code,
      index: partIndex++
    });
    
    lastIndex = match.index + fullMatch.length;
  }
  
  // Add remaining text
  if (lastIndex < text.length) {
    const remainingText = text.slice(lastIndex);
    if (remainingText.trim()) {
      parts.push({
        type: 'text',
        content: remainingText,
        index: partIndex++
      });
    }
  }
  
  // If no inline code was found, return the entire text as one part
  if (parts.length === 0 && text.trim()) {
    parts.push({
      type: 'text',
      content: text,
      index: startIndex
    });
  }
  
  return parts;
};
