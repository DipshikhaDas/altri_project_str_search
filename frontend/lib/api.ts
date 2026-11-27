import "server-only";
import { notFound } from "next/navigation";
import type { components } from "./api-types";

type Schemas = components["schemas"];

export type ClientSummary = Schemas["ClientSummary"];
export type ClientDetail = Schemas["ClientDetail"];
export type Recommendations = Schemas["Recommendations"];
export type RankedDeal = Schemas["RankedDeal"];
export type ExcludedDeal = Schemas["ExcludedDeal"];
export type Market = Schemas["Market"];
export type MarketSuggestion = Schemas["MarketSuggestion"];
export type Feedback = Schemas["Feedback"];
export type Flag = Schemas["Flag"];
export type FeedbackInput = Schemas["FeedbackIn"];

function apiUrl(path: string): string {
  const base = process.env.API_URL;
  if (!base) {
    throw new Error("API_URL is not set");
  }
  return `${base}${path}`;
}

async function get<T>(path: string, notFoundOn404: boolean): Promise<T> {
  const response = await fetch(apiUrl(path), { cache: "no-store" });
  if (response.status === 404 && notFoundOn404) {
    notFound();
  }
  if (!response.ok) {
    throw new Error(`GET ${path} failed: ${response.status} ${response.statusText}`);
  }
  return (await response.json()) as T;
}

export function getClients(): Promise<ClientSummary[]> {
  return get("/clients", false);
}

export function getClient(id: string): Promise<ClientDetail> {
  return get(`/clients/${encodeURIComponent(id)}`, true);
}

export function getRecommendations(id: string): Promise<Recommendations> {
  return get(`/clients/${encodeURIComponent(id)}/recommendations`, true);
}

export function getAllMarkets(): Promise<Market[]> {
  return get("/markets", false);
}

export function getMarkets(id: string): Promise<MarketSuggestion[]> {
  return get(`/clients/${encodeURIComponent(id)}/markets`, true);
}

export async function postFeedback(
  input: FeedbackInput,
): Promise<{ ok: true } | { ok: false; error: string }> {
  const response = await fetch(apiUrl("/feedback"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
    cache: "no-store",
  });
  if (response.ok) {
    return { ok: true };
  }
  if (response.status === 404) {
    return { ok: false, error: "Client or deal not found" };
  }
  return { ok: false, error: `Feedback failed: ${response.status} ${response.statusText}` };
}

export async function postSignals(id: string): Promise<boolean> {
  const response = await fetch(apiUrl(`/clients/${encodeURIComponent(id)}/signals`), {
    method: "POST",
    cache: "no-store",
  });
  return response.ok;
}
