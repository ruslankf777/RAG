'use client';

import { clsx } from 'clsx';

interface AgentStatusProps {
  agentName?: string; // Make optional
  isThinking?: boolean;
  progress?: number;
  className?: string;
}

export default function AgentStatus({ 
  agentName = 'TAU System', // Provide default value
  isThinking = false, 
  progress = 0,
  className 
}: AgentStatusProps) {
  const getAgentIcon = (name: string) => {
    if (!name) return '🤖'; // Default icon if name is undefined
    if (name.includes('System') || name.includes('Switched')) return '⚙️';
    if (name.includes('Requirements_Analysis_Agent')) return '📋';
    if (name.includes('Test_Planning_Agent')) return '🧪';
    if (name.includes('Test_Enhancement_Agent')) return '🚀';
    if (name.includes('supervisor')) return '👨‍💼';
    if (name.includes('Supervisor')) return '👨‍💼';
    if (name.includes('Assistant')) return '🤖';
    return '🤖';
  };

  const getAgentColor = (name: string) => {
    if (!name) return 'text-gray-600'; // Default color if name is undefined
    if (name.includes('System') || name.includes('Switched')) return 'text-yellow-600';
    if (name.includes('Requirements_Analysis_Agent')) return 'text-blue-600';
    if (name.includes('Test_Planning_Agent')) return 'text-green-600';
    if (name.includes('Test_Enhancement_Agent')) return 'text-purple-600';
    if (name.includes('supervisor') || name.includes('Supervisor')) return 'text-purple-600';
    if (name.includes('Assistant')) return 'text-indigo-600';
    return 'text-gray-600';
  };

  const getAgentBgColor = (name: string) => {
    if (!name) return 'bg-gray-100'; // Default background if name is undefined
    if (name.includes('System') || name.includes('Switched')) return 'bg-yellow-100';
    if (name.includes('Requirements_Analysis_Agent')) return 'bg-blue-100';
    if (name.includes('Test_Planning_Agent')) return 'bg-green-100';
    if (name.includes('Test_Enhancement_Agent')) return 'bg-purple-100';
    if (name.includes('supervisor') || name.includes('Supervisor')) return 'bg-purple-100';
    if (name.includes('Assistant')) return 'bg-indigo-100';
    return 'bg-gray-100';
  };

  return (
    <div className={clsx(
      "flex items-center justify-between p-3 rounded-lg border",
      getAgentBgColor(agentName),
      "border-gray-200",
      className
    )}>
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <span className="text-lg">{getAgentIcon(agentName)}</span>
          <div>
            <p className={clsx(
              "text-sm font-medium",
              getAgentColor(agentName)
            )}>
              {agentName?.replace('_', ' ') || 'TAU System'}
            </p>
            <p className="text-xs text-gray-500">
              {isThinking ? 'Processing...' : 'Ready'}
            </p>
          </div>
        </div>
      </div>
      
      {isThinking && (
        <div className="flex items-center gap-2">
          <div className="flex space-x-1">
            <div className="w-2 h-2 bg-current rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
            <div className="w-2 h-2 bg-current rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
            <div className="w-2 h-2 bg-current rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
          </div>
          {progress > 0 && (
            <div className="text-xs text-gray-500">
              {Math.round(progress)}%
            </div>
          )}
        </div>
      )}
      
      {!isThinking && progress > 0 && (
        <div className="text-xs text-gray-500">
          Complete
        </div>
      )}
    </div>
  );
} 