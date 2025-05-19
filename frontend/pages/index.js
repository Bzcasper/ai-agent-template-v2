import { useState, useEffect, useRef } from 'react';
import Head from 'next/head';
import { useRouter } from 'next/router';
import AgentChat from '../components/AgentChat';
import AgentSelector from '../components/AgentSelector';
import Sidebar from '../components/Sidebar';

export default function Home() {
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const router = useRouter();
  
  // Sample agent definitions (in a real app, these would come from an API)
  const availableAgents = [
    {
      id: "research-agent-v1",
      name: "Research Assistant",
      description: "Helps research topics and summarize information",
      icon: "📚",
      capabilities: ["Web search", "Document analysis", "Report creation"]
    },
    {
      id: "coding-assistant",
      name: "Coding Assistant",
      description: "Helps write, debug, and explain code",
      icon: "💻", 
      capabilities: ["Code generation", "Code explanation", "Error debugging"]
    },
    {
      id: "data-analyst",
      name: "Data Analyst",
      description: "Analyze and visualize data",
      icon: "📊",
      capabilities: ["Data interpretation", "Statistical analysis", "Chart generation"]
    }
  ];
  
  // Handle agent selection
  useEffect(() => {
    const { agent } = router.query;
    if (agent) {
      const foundAgent = availableAgents.find(a => a.id === agent);
      if (foundAgent) {
        setSelectedAgent(foundAgent);
      }
    }
  }, [router.query]);
  
  return (
    <div className="h-screen flex bg-gray-100">
      <Head>
        <title>AI Agent Platform</title>
        <meta name="description" content="Platform for interacting with AI agents" />
        <link rel="icon" href="/favicon.ico" />
      </Head>
      
      {/* Sidebar for navigation */}
      <Sidebar 
        open={sidebarOpen} 
        setOpen={setSidebarOpen} 
        agents={availableAgents}
        onSelectAgent={setSelectedAgent}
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
                  <h1 className="text-xl font-bold text-gray-900">AI Agent Platform</h1>
                </div>
              </div>
            </div>
          </div>
        </header>
        
        {/* Page content */}
        <main className="flex-1 overflow-auto bg-white">
          <div className="py-6">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 md:px-8">
              {!selectedAgent ? (
                <div className="max-w-3xl mx-auto">
                  <h1 className="text-2xl font-semibold text-gray-900 mb-6">Choose an Agent</h1>
                  <AgentSelector 
                    agents={availableAgents} 
                    onSelect={setSelectedAgent} 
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