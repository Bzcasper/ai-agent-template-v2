import { useState, useEffect, useCallback } from 'react';
import { v4 as uuidv4 } from 'uuid';

interface Message {
  role: 'user' | 'agent';
  content: string;
  timestamp: string;
  metadata?: any;
  error?: boolean;
}

export function useChatSession(agentId: string) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [inputValue, setInputValue] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);

  // Initialize session
  useEffect(() => {
    // Check localStorage for existing session
    const storedSessionId = localStorage.getItem(`chat_session_${agentId}`);
    
    if (storedSessionId) {
      setSessionId(storedSessionId);
      
      // Try to load messages from localStorage
      const storedMessages = localStorage.getItem(`chat_messages_${storedSessionId}`);
      if (storedMessages) {
        try {
          setMessages(JSON.parse(storedMessages));
        } catch (e) {
          console.error('Failed to parse stored messages', e);
        }
      }
    } else {
      // Create new session
      const newSessionId = `session_${uuidv4()}`;
      setSessionId(newSessionId);
      localStorage.setItem(`chat_session_${agentId}`, newSessionId);
    }
  }, [agentId]);

  // Save messages to localStorage when they change
  useEffect(() => {
    if (sessionId && messages.length > 0) {
      localStorage.setItem(`chat_messages_${sessionId}`, JSON.stringify(messages));
    }
  }, [messages, sessionId]);

  // Send a message to the agent
  const sendMessage = useCallback(
    async (content: string) => {
      if (!sessionId || !content.trim() || isLoading) return;

      // Reset error state
      setError(null);
      
      // Add user message to chat
      const userMessage: Message = {
        role: 'user',
        content: content.trim(),
        timestamp: new Date().toISOString(),
      };
      
      setMessages((prev) => [...prev, userMessage]);
      setInputValue('');
      setIsLoading(true);

      try {
        // Decide whether to use streaming or regular endpoint
        const useStreaming = true; // Set to false to disable streaming
        
        if (useStreaming) {
          await handleStreamingResponse(userMessage.content);
        } else {
          await handleRegularResponse(userMessage.content);
        }
      } catch (err) {
        console.error('Error sending message:', err);
        setError(err instanceof Error ? err.message : 'An error occurred');
        setIsLoading(false);
      }
    },
    [sessionId, isLoading]
  );

  // Handle regular (non-streaming) response
  const handleRegularResponse = async (userContent: string) => {
    try {
      const response = await fetch(`/api/agents/${agentId}/query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: userContent,
          session_id: sessionId,
        }),
      });

      if (!response.ok) {
        throw new Error(`Error: ${response.status} ${response.statusText}`);
      }

      const data = await response.json();

      // Add agent response to chat
      setMessages((prev) => [
        ...prev,
        {
          role: 'agent',
          content: data.response,
          timestamp: data.timestamp || new Date().toISOString(),
          metadata: data.metadata,
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  // Handle streaming response
  const handleStreamingResponse = async (userContent: string) => {
    try {
      // Create a placeholder for the streaming response
      const placeholderId = Date.now().toString();
      setMessages((prev) => [
        ...prev,
        {
          role: 'agent',
          content: '',
          timestamp: new Date().toISOString(),
          metadata: { streaming: true },
          id: placeholderId,
        },
      ]);

      // Set up event source for streaming
      const eventSource = new EventSource(
        `/api/agents/${agentId}/stream?query=${encodeURIComponent(
          userContent
        )}&session_id=${sessionId}`
      );

      let fullContent = '';
      let finalMetadata = {};

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          fullContent += data.chunk;

          // Update the placeholder message with the current content
          setMessages((prev) =>
            prev.map((msg) =>
              'id' in msg && msg.id === placeholderId
                ? {
                    ...msg,
                    content: fullContent,
                    metadata: { ...msg.metadata, ...data.metadata },
                  }
                : msg
            )
          );

          // If this is the final chunk, close the connection and update metadata
          if (data.done) {
            eventSource.close();
            setIsLoading(false);

            // Save final metadata
            if (data.metadata) {
              finalMetadata = data.metadata;
            }

            // Update the final message
            setMessages((prev) =>
              prev.map((msg) =>
                'id' in msg && msg.id === placeholderId
                  ? {
                      role: 'agent',
                      content: fullContent,
                      timestamp: new Date().toISOString(),
                      metadata: finalMetadata,
                    }
                  : msg
              )
            );
          }
        } catch (e) {
          console.error('Error parsing stream data:', e);
        }
      };

      eventSource.onerror = (err) => {
        console.error('EventSource error:', err);
        eventSource.close();
        setIsLoading(false);

        // Update the message to show error
        setMessages((prev) =>
          prev.map((msg) =>
            'id' in msg && msg.id === placeholderId
              ? {
                  role: 'agent',
                  content:
                    fullContent ||
                    'Sorry, there was an error processing your request.',
                  timestamp: new Date().toISOString(),
                  error: true,
                }
              : msg
          )
        );
      };
    } catch (error) {
      console.error('Error setting up streaming:', error);
      setIsLoading(false);
      setError(
        error instanceof Error
          ? error.message
          : 'Failed to establish streaming connection'
      );
    }
  };

  return {
    messages,
    isLoading,
    inputValue,
    setInputValue,
    sessionId,
    sendMessage,
    error,
  };
}