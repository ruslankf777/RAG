'use client';

import { clsx } from 'clsx';
import { WrenchScrewdriverIcon } from '@heroicons/react/24/outline';

interface ToolCallMessageProps {
  content: string;
  agentName?: string;
  toolCalls?: unknown[];
  className?: string;
}

export default function ToolCallMessage({ 
  content, 
  agentName,
  toolCalls,
  className 
}: ToolCallMessageProps) {
  return (
    <div className={clsx(
      "flex justify-start",
      className
    )}>
      <div className="bg-blue-50 border border-blue-200 rounded-lg px-4 py-2 max-w-[80%]">
        <div className="flex items-start space-x-2">
          {/* Tool Icon */}
          <WrenchScrewdriverIcon className="w-4 h-4 text-blue-600 mt-0.5 flex-shrink-0" />
          
          <div className="flex-1">
            {/* Agent Name */}
            {agentName && (
              <p className="text-xs text-blue-600 font-medium mb-1">
                {agentName}
              </p>
            )}
            
            {/* Content */}
            <p className="text-sm text-blue-800">
              {content}
            </p>
            
            {/* Tool Details */}
            {toolCalls && toolCalls.length > 0 && (
              <div className="mt-2 pt-2 border-t border-blue-200">
                <p className="text-xs text-blue-600 font-medium mb-1">
                  Tools being used:
                </p>
                <div className="flex flex-wrap gap-1">
                  {(toolCalls as Array<{ name: string }>).map((tool, index) => (
                    <span 
                      key={index}
                      className="inline-flex items-center px-2 py-1 rounded-full text-xs bg-blue-100 text-blue-700"
                    >
                      {tool.name}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
} 