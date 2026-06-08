export type CardType =
  | "repo"
  | "diagram"
  | "openapi"
  | "dependency"
  | "sequence"
  | "impact"
  | "confluence"
  | "splunk"
  | "dynatrace";

export interface RepoCardData {
  name: string;
  url: string;
  primary_language: string;
  languages: Record<string, number>;
  frameworks: string[];
  entry_points: string[];
  dependencies: Record<string, string[]>;
  top_level: string[];
}

export interface Card {
  type: CardType;
  data: any;
  tree?: string[];
}

export interface AgentEvent {
  type: "status" | "card" | "message" | "error";
  content?: string;
  tool?: string;
  args?: Record<string, any>;
  card?: Card;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content?: string;
  cards?: Card[];
  status?: string;
  pending?: boolean;
}

export interface HealthInfo {
  status: string;
  use_mocks: boolean;
  openai_configured: boolean;
  integrations: Record<string, string>;
}
