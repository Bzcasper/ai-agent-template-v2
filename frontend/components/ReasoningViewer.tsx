import { useState } from 'react';

interface ReasoningViewerProps {
  reasoning: {
    situation: string;
    objective: string;
    actions: string[];
    confidence: number;
  } | null;
  onClose: () => void;
}

export default function ReasoningViewer({ reasoning, onClose }: ReasoningViewerProps) {
  const [activeTab, setActiveTab] = useState<'situation' | 'objective' | 'actions'>('situation');
  
  if (!reasoning) {
    return (
      <div className="mt-3 p-3 bg-gray-50 rounded-md border border-gray-200">
        <div className="flex justify-between items-center mb-2">
          <h4 className="text-sm font-medium text-gray-700">Reasoning</h4>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
            <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        <p className="text-sm text-gray-500">No reasoning data available.</p>
      </div>
    );
  }
  
  return (
    <div className="mt-3 bg-gray-50 rounded-md border border-gray-200 overflow-hidden">
      <div className="flex justify-between items-center p-2 bg-gray-100">
        <h4 className="text-sm font-medium text-gray-700">SOARC Reasoning Process</h4>
        <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
          <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>
      
      {/* Tabs */}
      <div className="border-b border-gray-200">
        <nav className="flex -mb-px">
          <button
            className={`px-3 py-2 text-xs font-medium ${
              activeTab === 'situation'
                ? 'border-b-2 border-indigo-500 text-indigo-600'
                : 'text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
            onClick={() => setActiveTab('situation')}
          >
            Situation
          </button>
          <button
            className={`px-3 py-2 text-xs font-medium ${
              activeTab === 'objective'
                ? 'border-b-2 border-indigo-500 text-indigo-600'
                : 'text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
            onClick={() => setActiveTab('objective')}
          >
            Objective
          </button>
          <button
            className={`px-3 py-2 text-xs font-medium ${
              activeTab === 'actions'
                ? 'border-b-2 border-indigo-500 text-indigo-600'
                : 'text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
            onClick={() => setActiveTab('actions')}
          >
            Actions
          </button>
        </nav>
      </div>
      
      {/* Tab content */}
      <div className="p-3">
        {activeTab === 'situation' && (
          <div>
            <p className="text-xs text-gray-400 mb-1">SITUATION ANALYSIS</p>
            <p className="text-sm text-gray-700">{reasoning.situation}</p>
          </div>
        )}
        {activeTab === 'objective' && (
          <div>
            <p className="text-xs text-gray-400 mb-1">OBJECTIVE</p>
            <p className="text-sm text-gray-700">{reasoning.objective}</p>
          </div>
        )}
        {activeTab === 'actions' && (
          <div>
            <p className="text-xs text-gray-400 mb-1">ACTIONS TAKEN</p>
            {reasoning.actions.length > 0 ? (
              <ul className="text-sm text-gray-700 space-y-1 list-disc pl-4">
                {reasoning.actions.map((action, i) => (
                  <li key={i}>{action}</li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-gray-500">No specific actions recorded.</p>
            )}
          </div>
        )}
      </div>
      
      {/* Confidence indicator */}
      <div className="p-3 bg-gray-100 border-t border-gray-200">
        <div className="flex items-center">
          <span className="text-xs text-gray-500 mr-2">Confidence:</span>
          <div className="flex-1 bg-gray-200 rounded-full h-1.5">
            <div 
              className={`h-1.5 rounded-full ${
                reasoning.confidence >= 0.7 ? 'bg-green-500' :
                reasoning.confidence >= 0.4 ? 'bg-yellow-500' : 'bg-red-500'
              }`}
              style={{ width: `${Math.min(reasoning.confidence * 100, 100)}%` }}
            ></div>
          </div>
          <span className="text-xs text-gray-500 ml-2">{Math.round(reasoning.confidence * 100)}%</span>
        </div>
      </div>
    </div>
  );
}