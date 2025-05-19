import { useState, useEffect, useRef } from 'react';
import Head from 'next/head';
import { useRouter } from 'next/router';
import AgentChat from '../components/AgentChat';
import AgentSelector from '../components/AgentSelector';
import Sidebar from '../components/Sidebar';
import { useFetchAgents } from '../hooks/useFetchAgents';
import { Agent } from '../types/agents';
import LoadingSpinner from '../components/ui/LoadingSpinner';

export default function Home() {
  const [selectedAgent, setSelectedAgent] = useState<Agent | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const router = useRouter();
  
  // Fetch available agents
  const { agents, isLoading, error } = useFetchAgents();
  
  // Handle agent selection from URL parameter
  useEffect(() => {
    const { agent: agentId } = router.query;
    
    if (agentId && agents) {
      const foundAgent = agents.find(a => a.id === agentId);
      if (foundAgent) {
        setSelectedAgent(foundAgent);
      }
    }
  }, [router.query, agents]);
  
  // Handle agent selection
  const handleSelectAgent = (agent: Agent) => {
    setSelectedAgent(agent);
    // Update URL without full page refresh
    router.push(
      {
        pathname: router.pathname,
        query: { agent: agent.id },
      },
      undefined,
      { shallow: true }
    );
  };
  
  return (
    <div className="h-screen flex bg-gray-100">
      <Head>
        <title>{selectedAgent ? `${selectedAgent.name} | AI Agent Platform` : 'AI Agent Platform'}</title>
        <meta name="description" content="Next-generation AI agents with SOARC reasoning patterns" />
        <link rel="icon" href="/favicon.ico" />
      </Head>
      
      {/* Sidebar for navigation */}
      <Sidebar 
        open={sidebarOpen} 
        setOpen={setSidebarOpen} 
        agents={agents || []}
        onSelectAgent={handleSelectAgent}
        selectedAgentId={selectedAgent?.id}
      />
      
      {/* Main content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top navigation */}
        <header className="bg-white shadow-sm z-10">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between h-16">
              <div className="flex">
                <button
                  type="button"
                  className="px-4 border-r border-gray-200 text-gray-500 focus:outline-none focus:ring-2 focus:ring-inset focus:ring-indigo-500 md:hidden"
                  onClick={() => setSidebarOpen(true)}
                >
                  <span className="sr-only">Open sidebar</span>
                  <svg className="h-6 w-6" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 6h16M4 12h16M4 18h16" />
                  </svg>
                </button>
                <div className="flex-shrink-0 flex items-center">
                  <h1 className="text-xl font-bold text-gray-900">
                    AI Agent Platform
                    <span className="ml-2 text-xs text-indigo-600 font-normal bg-indigo-100 px-2 py-1 rounded-full">
                      SOARC Methodology
                    </span>
                  </h1>
                </div>
              </div>
            </div>
          </div>
        </header>
        
        {/* Page content */}
        <main className="flex-1 overflow-auto bg-white">
          <div className="py-6">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 md:px-8">
              {isLoading ? (
                <div className="flex flex-col items-center justify-center h-64">
                  <LoadingSpinner size="large" />
                  <p className="mt-4 text-gray-500">Loading available agents...</p>
                </div>
              ) : error ? (
                <div className="bg-red-50 border-l-4 border-red-400 p-4 rounded">
                  <div className="flex">
                    <div className="flex-shrink-0">
                      <svg className="h-5 w-5 text-red-400" viewBox="0 0 20 20" fill="currentColor">
                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                      </svg>
                    </div>
                    <div className="ml-3">
                      <p className="text-sm text-red-700">
                        Error loading agents: {error}
                      </p>
                    </div>
                  </div>
                </div>
              ) : !selectedAgent ? (
                <div className="max-w-3xl mx-auto">
                  <h1 className="text-2xl font-semibold text-gray-900 mb-6">Choose an Agent</h1>
                  <AgentSelector 
                    agents={agents || []} 
                    onSelect={handleSelectAgent} 
                  />
                </div>
              ) : (
                <AgentChat agent={selectedAgent} />
              )}
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}