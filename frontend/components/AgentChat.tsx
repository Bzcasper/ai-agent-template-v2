              <p className="text-sm text-gray-500 mt-1">
                I can help you with {agent.description.toLowerCase()} Ask me anything related to:
              </p>
              
              {/* Example queries */}
              <div className="mt-3 space-y-2">
                {agent.example_queries?.slice(0, 3).map((query, idx) => (
                  <button
                    key={idx}
                    className="block w-full text-left px-3 py-2 text-sm bg-indigo-50 hover:bg-indigo-100 text-indigo-700 rounded-md transition"
                    onClick={() => setInputValue(query)}
                  >
                    {query}
                  </button>
                ))}
              </div>
            </div>
          )}
          
          {messages.map((message, index) => (
            <div 
              key={index} 
              className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div 
                className={`rounded-lg px-4 py-2 max-w-3xl ${
                  message.role === 'user' 
                    ? 'bg-indigo-600 text-white' 
                    : message.error 
                      ? 'bg-red-50 border border-red-200 text-gray-900' 
                      : 'bg-white border border-gray-200 text-gray-900'
                }`}
              >
                {/* Message content */}
                <div className="prose prose-sm max-w-none">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {message.content}
                  </ReactMarkdown>
                </div>
                
                {/* Message footer with metadata */}
                <div className="mt-2 flex items-center justify-between text-xs">
                  <span className={`${message.role === 'user' ? 'text-indigo-200' : 'text-gray-400'}`}>
                    {formatDistance(new Date(message.timestamp), new Date(), { addSuffix: true })}
                  </span>
                  
                  {message.role === 'agent' && message.metadata?.confidence && (
                    <div className="flex space-x-2 items-center">
                      <ConfidenceIndicator 
                        confidence={message.metadata.confidence} 
                      />
                      <button 
                        onClick={() => toggleReasoning(index)}
                        className="text-indigo-500 hover:text-indigo-700"
                      >
                        {selectedMessageIndex === index && showReasoning ? 'Hide reasoning' : 'Show reasoning'}
                      </button>
                    </div>
                  )}
                </div>
                
                {/* Reasoning viewer */}
                {selectedMessageIndex === index && showReasoning && (
                  <ReasoningViewer 
                    reasoning={getReasoningData(index)}
                    onClose={() => setShowReasoning(false)}
                  />
                )}
              </div>
            </div>
          ))}
          
          {/* Loading message */}
          {isLoading && (
            <div className="flex justify-start">
              <div className="rounded-lg px-4 py-2 max-w-3xl bg-white border border-gray-200 text-gray-900">
                <div className="flex items-center space-x-2">
                  <LoadingSpinner size="small" />
                  <p className="text-gray-500 text-sm">{agent.name} is thinking...</p>
                </div>
              </div>
            </div>
          )}
          
          {/* Error message */}
          {error && (
            <div className="flex justify-center">
              <div className="rounded-lg px-4 py-2 max-w-3xl bg-red-50 border border-red-200 text-red-700">
                <p className="text-sm">Error: {error}</p>
                <p className="text-xs mt-1">Please try again or refresh the page.</p>
              </div>
            </div>
          )}
          
          <div ref={messagesEndRef} />
        </div>
      </div>
      
      {/* Input form */}
      <InputArea
        value={inputValue}
        onChange={setInputValue}
        onSubmit={handleSubmit}
        isLoading={isLoading}
        placeholder={`Ask ${agent.name} a question...`}
        agentName={agent.name}
      />
    </div>
  );
}