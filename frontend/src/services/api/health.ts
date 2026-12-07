import { apiGet } from "./client";
import type {
  SystemHealth,
  DatabaseHealth,
} from "../../types/api";

export function getSystemHealth() {
  return apiGet<SystemHealth>("/health");
}

export function getDatabaseHealth() {
  return apiGet<DatabaseHealth>("/health/database");
}