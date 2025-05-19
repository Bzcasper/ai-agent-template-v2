export interface Agent {
  id: string;
  name: string;
  description: string;
  type: string;
  capabilities: string[];
  example_queries: string[];
  metadata?: {
    icon?: string;
    category?: string;
    topics?: string[];
    avg_processing_time?: number;
    uses_rag?: boolean;
    creator?: string;
    [key: string]: any;
  };
}