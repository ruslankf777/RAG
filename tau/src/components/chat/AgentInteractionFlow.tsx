'use client';

import { useState, useEffect } from 'react';
import { clsx } from 'clsx';

interface AgentInteractionFlowProps {
  messageData: Record<string, unknown>; // The raw message data from the API
  className?: string;
}

interface ProcessedMessage {
  id: string;
  content: string;
  agentName?: string;
  type: 'human' | 'ai' | 'tool' | 'thought' | 'final';
  timestamp: string;
  metadata?: {
    tool_calls?: unknown[];
    evaluation_result?: string;
    confidence_score?: number;
    escalation_details?: string;
    retry_count?: number;
    query_transformation_history?: string[];
  };
}

export default function AgentInteractionFlow({ messageData, className }: AgentInteractionFlowProps) {
  const [processedMessages, setProcessedMessages] = useState<ProcessedMessage[]>([]);
  const [activeAgents, setActiveAgents] = useState<string[]>([]);
  const [finalResponse, setFinalResponse] = useState<string>('');

  useEffect(() => {
    if (!messageData?.messages) return;

    const processedMessages: ProcessedMessage[] = [];
    const active: string[] = [];

    const rawMessages = messageData.messages as Array<Record<string, unknown>>;
    rawMessages.forEach((msg: Record<string, unknown>, index: number) => {
      // Determine message type
      let type: ProcessedMessage['type'] = 'ai';
      let agentName = (msg.name as string) || 'Unknown Agent';
      const content = (msg.content as string) || '';

      // Extract metadata if available
      const metadata: ProcessedMessage['metadata'] = {};
      
      if (msg.response_metadata) {
        const responseMetadata = msg.response_metadata as Record<string, unknown>;
        if (responseMetadata.token_usage) {
          metadata.confidence_score = 0.9; // Default confidence
        }
      }

      // Check for evaluation results
      if (content.includes('evaluation_result') || content.includes('confidence_score')) {
        try {
          const evaluationMatch = content.match(/"evaluation_result":"([^"]+)"/);
          const confidenceMatch = content.match(/"confidence_score":([0-9.]+)/);
          const retryMatch = content.match(/"retry_count":([0-9]+)/);
          
          if (evaluationMatch) metadata.evaluation_result = evaluationMatch[1];
          if (confidenceMatch) metadata.confidence_score = parseFloat(confidenceMatch[1]);
          if (retryMatch) metadata.retry_count = parseInt(retryMatch[1]);
        } catch {
          // Ignore parsing errors
        }
      }

      // Determine message type and styling
      if (msg.type === 'human') {
        type = 'human';
        agentName = 'User';
      } else if (msg.type === 'tool') {
        type = 'tool';
        agentName = 'System';
      } else if (content.includes('Transferring') || content.includes('transferred')) {
        type = 'thought';
        agentName = 'System';
      } else if (content.includes('⚠️') || content.includes('ESCALATED') || content.includes('Final issue:')) {
        type = 'final';
        agentName = 'Quality Control System';
        setFinalResponse(content);
      } else if (content.length < 100 && !content.includes('Certainly!') && !content.includes('Hello!')) {
        type = 'thought';
      }

      // Track active agents
      if (agentName && agentName !== 'User' && agentName !== 'System' && !active.includes(agentName)) {
        active.push(agentName);
      }

      processedMessages.push({
        id: (msg.id as string) || `msg-${index}`,
        content,
        agentName,
        type,
        timestamp: new Date().toLocaleTimeString(),
        metadata
      });
    });

    setProcessedMessages(processedMessages);
    setActiveAgents(active);
  }, [messageData]);

  const renderMessage = (message: ProcessedMessage) => {
    const isThought = message.type === 'thought';
    const isFinal = message.type === 'final';
    const isTool = message.type === 'tool';
    const isHuman = message.type === 'human';

    return (
      <div key={message.id} className={clsx(
        "flex mb-3",
        isHuman ? 'justify-end' : 'justify-start'
      )}>
        <div className={clsx(
          "max-w-[85%] rounded-lg px-4 py-3",
          isHuman
            ? 'bg-indigo-600 text-white'
            : isThought
              ? 'bg-gray-50 border border-gray-200 text-gray-600 text-xs italic'
              : isFinal
                ? 'bg-red-50 border border-red-200 text-red-800'
                : isTool
                  ? 'bg-yellow-50 border border-yellow-200 text-yellow-800 text-sm'
                  : message.agentName?.includes('Test_Planning_Agent')
                    ? 'bg-green-50 border border-green-200 text-green-800'
                    : message.agentName?.includes('Supervisor')
                      ? 'bg-purple-50 border border-purple-200 text-purple-800'
                      : 'bg-blue-50 border border-blue-200 text-blue-800'
        )}>
          {/* Agent Badge */}
          {!isHuman && message.agentName && (
            <div className="flex items-center gap-2 mb-2">
              <span className={clsx(
                "text-xs font-medium px-2 py-1 rounded-full",
                isThought
                  ? 'bg-gray-200 text-gray-700'
                  : isFinal
                    ? 'bg-red-200 text-red-700'
                    : isTool
                      ? 'bg-yellow-200 text-yellow-700'
                      : message.agentName?.includes('Test_Planning_Agent')
                        ? 'bg-green-200 text-green-700'
                        : message.agentName?.includes('Supervisor')
                          ? 'bg-purple-200 text-purple-700'
                          : 'bg-blue-200 text-blue-700'
              )}>
                {message.agentName.replace(/_/g, ' ')}
              </span>
              
              {/* Icons */}
              {isThought && <span className="text-xs text-gray-500">💭</span>}
              {isFinal && <span className="text-xs text-red-600">⚠️</span>}
              {isTool && <span className="text-xs text-yellow-600">⚙️</span>}
              {message.agentName?.includes('Test_Planning_Agent') && (
                <span className="text-xs text-green-600">🧪</span>
              )}
              {message.agentName?.includes('Supervisor') && (
                <span className="text-xs text-purple-600">👨‍💼</span>
              )}
            </div>
          )}

          {/* Thought Label */}
          {isThought && (
            <div className="flex items-center gap-1 mb-2">
              <span className="text-xs text-gray-500">💭</span>
              <span className="text-xs text-gray-500 italic">Intermediate Thought</span>
            </div>
          )}

          {/* Content */}
          <div className={clsx(
            "whitespace-pre-wrap leading-relaxed",
            isThought ? "text-xs italic" : "text-sm"
          )}>
            {message.content}
          </div>

          {/* Metadata */}
          {message.metadata && (message.metadata.evaluation_result || message.metadata.confidence_score) && (
            <div className="mt-3 p-2 bg-gray-50 rounded text-xs">
              {message.metadata.evaluation_result && (
                <div className="mb-1">
                  <strong>Evaluation:</strong> {message.metadata.evaluation_result}
                </div>
              )}
              {message.metadata.confidence_score && (
                <div className="mb-1">
                  <strong>Confidence:</strong> {(message.metadata.confidence_score * 100).toFixed(1)}%
                </div>
              )}
              {message.metadata.retry_count && (
                <div>
                  <strong>Retry Count:</strong> {message.metadata.retry_count}
                </div>
              )}
            </div>
          )}

          {/* Timestamp */}
          <p className={clsx(
            "text-xs mt-2 opacity-70",
            isHuman ? 'text-indigo-200' : 'text-gray-500'
          )}>
            {message.timestamp}
          </p>
        </div>
      </div>
    );
  };

  return (
    <div className={clsx("bg-white rounded-lg shadow-sm border border-gray-200", className)}>
      {/* Header */}
      <div className="p-4 border-b border-gray-200">
        <h3 className="text-lg font-medium text-gray-900">Agent Interaction Flow</h3>
        <p className="text-sm text-gray-500">Detailed view of agent interactions and processing steps</p>
      </div>

      {/* Active Agents */}
      {activeAgents.length > 0 && (
        <div className="px-4 py-3 border-b border-gray-200 bg-blue-50">
          <div className="flex flex-wrap gap-3">
            <div className="flex items-center gap-2">
              <span className="text-sm font-medium text-blue-700">🟢 Active Agents:</span>
              {activeAgents.map((agent, index) => (
                <span key={index} className="text-xs bg-blue-200 text-blue-700 px-2 py-1 rounded-full">
                  {agent}
                </span>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Messages */}
      <div className="p-4 space-y-2 max-h-96 overflow-y-auto">
        {processedMessages.map(renderMessage)}
      </div>

      {/* Final Response Summary */}
      {finalResponse && (
        <div className="p-4 border-t border-gray-200 bg-red-50">
          <h4 className="text-sm font-medium text-red-800 mb-2">⚠️ Final Response (Escalated)</h4>
          <div className="text-sm text-red-700 whitespace-pre-wrap">
            {finalResponse}
          </div>
        </div>
      )}
    </div>
  );
} 