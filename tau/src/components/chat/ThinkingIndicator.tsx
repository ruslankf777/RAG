'use client';

import { clsx } from 'clsx';
import { CpuChipIcon } from '@heroicons/react/24/outline';

interface ThinkingIndicatorProps {
  agentName?: string;
  message?: string;
  className?: string;
}

export default function ThinkingIndicator({ 
  agentName = 'Assistant', 
  message = "thinking...",
  className 
}: ThinkingIndicatorProps) {
  const getAgentIcon = (name: string) => {
    if (!name) return '🤖'; 
    if (name.includes('System') || name.includes('Switched')) return '⚙️';
    if (name.includes('Requirements_Analysis_Agent')) return '📋';
    if (name.includes('Test_Planning_Agent')) return '🧪';
    if (name.includes('Test_Enhancement_Agent')) return '🚀';
    if (name.includes('supervisor')) return '👨‍💼';
    return '🤖';
  };

  return (
    <div className={clsx(
      "flex items-start gap-3 mb-4",
      className
    )}>
      {/* Avatar */}
      <div className="flex-shrink-0 w-8 h-8 rounded-full bg-gray-600 text-white flex items-center justify-center text-xs font-medium shadow-sm border border-gray-300 border-opacity-20">
        <CpuChipIcon className="w-4 h-4" />
      </div>

      {/* Thinking Bubble */}
      <div className="max-w-[85%] sm:max-w-[70%]">
        {/* Header */}
        <div className="flex items-center gap-2 mb-1 text-xs text-gray-500">
          <CpuChipIcon className="w-3 h-3" />
          <span className="font-medium">{agentName}</span>
        </div>

        {/* Bubble */}
        <div className="bg-gradient-to-br from-gray-50 to-gray-100 text-gray-800 border border-gray-200 border-opacity-20 rounded-2xl rounded-bl-md px-4 py-3 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2">
              <span className="text-lg">{getAgentIcon(agentName)}</span>
              <span className="text-sm text-gray-600 italic">
                {message}
              </span>
            </div>
            
            <div className="flex space-x-1 ml-auto">
              <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
              <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
              <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}