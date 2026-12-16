import { apiGet, apiGetHealth } from "./client";
import type {
  DatabaseHealth,
  LLMHealth,
  SystemHealth,
  SystemOverview,
} from "../../types/api";

export function getSystemHealth() {
  return apiGetHealth<SystemHealth>("/health");
}

export function getDatabaseHealth() {
  return apiGetHealth<DatabaseHealth>("/health/database");
}

export function getLlmHealth() {
  return apiGetHealth<LLMHealth>("/health/llm");
}

export function getSystemOverview() {
  return apiGet<SystemOverview>("/health/overview");
}
