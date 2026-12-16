export interface SystemHealth {
  status: string;
}

export interface DatabaseHealth {
  status: string;
  database: string;
  latency_ms: number;
}

export interface LLMHealth {
  status: string;
  ollama: string;
  model: string;
  model_available: boolean;
  latency_ms: number;
}

export interface ApplicationInfo {
  status: string;
  name: string;
  version: string;
  environment: string;
  python_version: string;
  uptime_seconds: number;
}

export interface ContentCounts {
  users: number;
  conversations: number;
  messages: number;
  memories: number;
}

export interface LLMMetrics {
  chat_requests: number;
  chat_errors: number;
  average_latency_ms: number;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  summarization_failures: number;
}

export interface SystemOverview {
  application: ApplicationInfo;
  counts: ContentCounts;
  llm_metrics: LLMMetrics;
}
