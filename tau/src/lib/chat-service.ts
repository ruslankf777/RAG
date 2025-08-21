/**
 * TAU Chat Service
 * Handles communication with LangGraph backend using LangGraph SDK
 */

import { Client } from "@langchain/langgraph-sdk";

// Configuration
const LANGGRAPH_API_URL = process.env.LANGGRAPH_API_URL || 'http://localhost:2024';
const GRAPH_NAME = 'qa_test_assistant';

// Types for our application
export interface ChatMessage {
  id: string;
  type: 'human' | 'ai' | 'tool';
  content: string;
  additional_kwargs?: Record<string, unknown>;
  response_metadata?: Record<string, unknown>;
  name?: string;
  tool_calls?: Array<{
    id: string;
    name: string;
    args: Record<string, unknown>;
    type: string;
  }>;
  tool_call_id?: string;
  timestamp?: Date;
  example?: boolean;
  usage_metadata?: {
    input_tokens: number;
    output_tokens: number;
    total_tokens: number;
  };
}

export interface ChatState {
  messages: ChatMessage[];
  context?: Record<string, unknown>;
}

export interface ChatResponse {
  messages: ChatMessage[];
  generation: string;
  evaluation_result?: string;
  evaluation_reasoning?: string;
  confidence_score?: number;
}

// Initialize LangGraph client
export const langGraphClient = new Client({
  apiUrl: LANGGRAPH_API_URL,
});

/**
 * Chat Service Class
 * Provides methods to interact with LangGraph backend
 */
export class ChatService {
  private client: Client;
  private assistantId: string;

  constructor(assistantId: string = GRAPH_NAME) {
    this.client = langGraphClient;
    this.assistantId = assistantId;
  }

  /**
   * Send a message to the assistant and get streaming response
   */
  async *streamChat(
    message: string,
    threadId?: string,
    config?: Record<string, unknown>
  ): AsyncGenerator<ChatMessage, void, unknown> {
    try {
      const input = {
        messages: [
          {
            type: 'human' as const,
            content: message,
            id: crypto.randomUUID(),
          }
        ]
      };

      const actualThreadId = threadId || null;
      const stream = actualThreadId 
        ? this.client.runs.stream(actualThreadId, this.assistantId, {
            input,
            config: config || {},
            streamMode: 'messages' as const,
          })
        : this.client.runs.stream(null, this.assistantId, {
            input,
            config: config || {},
            streamMode: 'messages' as const,
          });

      for await (const event of stream) {
        if (event.event === 'messages/partial' || event.event === 'messages/complete') {
          const messages = event.data as unknown;
          if (Array.isArray(messages)) {
            for (const msg of messages) {
              yield {
                id: msg.id || crypto.randomUUID(),
                type: msg.type as 'human' | 'ai' | 'tool',
                content: msg.content || '',
                additional_kwargs: msg.additional_kwargs,
                response_metadata: msg.response_metadata,
                name: msg.name,
                tool_calls: msg.tool_calls,
                tool_call_id: msg.tool_call_id,
                timestamp: new Date(),
                example: msg.example,
                usage_metadata: msg.usage_metadata,
              };
            }
          }
        }
      }
    } catch (error) {
      console.error('Error streaming chat:', error);
      throw error;
    }
  }

  /**
   * Get thread history
   */
  async getThreadHistory(threadId: string): Promise<ChatMessage[]> {
    try {
      const thread = await this.client.threads.get(threadId);
      const values = thread.values as { messages?: ChatMessage[] };
      return values?.messages || [];
    } catch (error) {
      console.error('Error fetching thread history:', error);
      return [];
    }
  }

  /**
   * Create a new thread
   */
  async createThread(): Promise<string> {
    try {
      const thread = await this.client.threads.create();
      return thread.thread_id;
    } catch (error) {
      console.error('Error creating thread:', error);
      throw error;
    }
  }

  /**
   * Get assistant information
   */
  async getAssistantInfo() {
    try {
      const assistants = await this.client.assistants.search();
      return assistants.find(a => a.graph_id === this.assistantId);
    } catch (error) {
      console.error('Error fetching assistant info:', error);
      return null;
    }
  }
}

// Export singleton instance
export const chatService = new ChatService();
