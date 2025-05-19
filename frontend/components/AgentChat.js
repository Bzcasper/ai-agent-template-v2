import { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { formatDistance } from 'date-fns';

export default function AgentChat({ agent }) {
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const messagesEndRef = useRef(null);
  
  // Initialize session
  useEffect(() => {
    // Generate a random session ID if none exists
    if (!sessionId) {
      setSessionId(`session_${Date.now()}`);
    }
    
    // Start with a welcome message from the agent
    setMessages([
      {
        role: 'agent',
        content: `Hi! I'm ${agent.name}. ${agent.description}. How can I help you today?`,
        timestamp: new Date(),
      }
    ]);
  }, [agent, sessionId]);
  
  // Auto-scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);
  
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!inputValue.trim() || isLoading) return;
    
    const userMessage = {
      role: 'user',
      content: inputValue,
      timestamp: new Date(),
    };
    
    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);
    
    try {
      // Determine whether to use streaming or non-streaming endpoint
      const useStreaming = true; // Set to false to disable streaming
      
      if (useStreaming) {
        await handleStreamingResponse(userMessage);
      } else {
        await handleRegularResponse(userMessage);
      }
    } catch (error) {
      console.error('Error sending message:', error);
      setMessages(prev => [...prev, {
        role: 'agent',
        content: 'Sorry, I encountered an error while processing your request. Please try again.',
        timestamp: new Date(),
        error: true,
      }]);
      setIsLoading(false);
    }
  };
  
  const handleRegularResponse = async (userMessage) => {
    try {
      const response = await fetch('/api/agent/query', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query: userMessage.content,
          agent_id: agent.id,
          session_id: sessionId,
        }),
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      
      setMessages(prev => [...prev, {
        role: 'agent',
        content: data.response,
        timestamp: new Date(),
      }]);
    } finally {
      setIsLoading(false);
    }
  };
  
  const handleStreamingResponse = async (userMessage) => {
    try {
      // Create placeholder for streaming response
      const placeholderId = Date.now();
      setMessages(prev => [...prev, {
        id: placeholderId,
        role: 'agent',
        content: '',
        timestamp: new Date(),
        streaming: true,
      }]);
      
      // Set up event source for streaming
      const eventSource = new EventSource(`/api/agent/query/stream?query=${encodeURIComponent(userMessage.content)}&agent_id=${agent.id}&session_id=${sessionId}`);
      
      let fullResponse = '';
      
      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          fullResponse += data.chunk;
          
          setMessages(prev => 
            prev.map(msg => 
              msg.id === placeholderId 
                ? { ...msg, content: fullResponse } 
                : msg
            )
          );
          
          if (data.done) {
            eventSource.close();
            setIsLoading(false);
            
            // Update the final message
            setMessages(prev => 
              prev.map(msg => 
                msg.id === placeholderId 
                  ? { ...msg, streaming: false } 
                  : msg
              )
            );
          }
        } catch (e) {
          console.error('Error parsing stream data:', e);
        }
      };
      
      eventSource.onerror = (error) => {
        console.error('EventSource error:', error);
        eventSource.close();
        setIsLoading(false);
        
        // Update message to show error
        setMessages(prev => 
          prev.map(msg => 
            msg.id === placeholderId 
              ? { 
                  ...msg, 
                  content: fullResponse || 'Sorry, there was an error processing your request.', 
                  streaming: false,
                  error: true
                } 
              : msg
          )
        );
      };
    } catch (error) {
      console.error('Error setting up streaming:', error);
      setIsLoading(false);
    }
  };
  
  return (
    <div className="flex flex-col h-[calc(100vh-6rem)]">
      {/* Agent header */}
      <div className="bg-white border-b border-gray-200 px-4 py-4 sm:px-6">
        <div className="flex items-center">
          <div className="flex-shrink-0 bg-gradient-to-r from-purple-600 to-indigo-600 rounded-full p-2">
            <span className="text-xl">{agent.icon}</span>
          </div>
          <div className="ml-3">
            <h2 className="text-lg font-medium text-gray-900">{agent.name}</h2>
            <p className="text-sm text-gray-500">{agent.description}</p>
          </div>
        </div>
      </div>
      
      {/* Chat messages */}
      <div className="flex-1 overflow-y-auto px-4 py-4 sm:px-6 bg-gray-50">
        <div className="space-y-4">
          {messages.map((message, index) => (
            <div 
              key={index} 
              className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div 
                className={`rounded-lg px-4 py-2 max-w-lg ${
                  message.role === 'user' 
                    ? 'bg-indigo-600 text-white' 
                    : message.error 
                      ? 'bg-red-50 border border-red-200 text-gray-900' 
                      : 'bg-white border border-gray-200 text-gray-900'
                }`}
              >
                <div className="prose prose-sm max-w-none">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {message.content}
                  </ReactMarkdown>
                </div>
                
                <div className="mt-1 text-xs text-right">
                  {message.streaming ? (
                    <span className="italic">Typing...</span>
                  ) : (
                    <span className={`${message.role === 'user' ? 'text-indigo-200' : 'text-gray-400'}`}>
                      {formatDistance(message.timestamp, new Date(), { addSuffix: true })}
                    </span>
                  )}
                </div>
              </div>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>
      </div>
      
      {/* Input form */}
      <div className="border-t border-gray-200 px-4 py-4 sm:px-6 bg-white">
        <form onSubmit={handleSubmit} className="flex space-x-4">
          <div className="flex-1">
            <label htmlFor="message" className="sr-only">Message</label>
            <input
              type="text"
              id="message"
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm"
              placeholder={`Ask ${agent.name} a question...`}
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              disabled={isLoading}
            />
          </div>
          <button
            type="submit"
            className={`inline-flex items-center rounded-md border border-transparent px-4 py-2 text-sm font-medium text-white shadow-sm ${
              isLoading || !inputValue.trim()
                ? 'bg-indigo-400 cursor-not-allowed'
                : 'bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2'
            }`}
            disabled={isLoading || !inputValue.trim()}
          >
            {isLoading ? 'Sending...' : 'Send'}
          </button>
        </form>
      </div>
    </div>
  );
}