export interface Poll {
  poll_id: string;
  question: string;
  options: string[];
  created_at: number;
  expires_at: number;
}

export interface Tally {
  counts: Record<number, number>;
  total: number;
  options: string[];
}

export interface PollResults extends Poll {
  counts: Record<number, number>;
  total: number;
  flagged_votes?: number;
}

const BASE = import.meta.env.VITE_API_URL ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (!res.ok) {
    const msg = await res.text().catch(() => res.statusText);
    throw new Error(msg || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getPoll(pollId: string): Promise<Poll> {
    return request(`/api/poll/${pollId}`);
  },

  getResults(pollId: string): Promise<PollResults> {
    return request(`/api/poll/${pollId}/results`);
  },

  createPoll(question: string, options: string[]): Promise<{ poll_id: string }> {
    return request("/api/poll", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, options }),
    });
  },

  castVote(pollId: string, optionIndex: number): Promise<{ ok: boolean }> {
    return request(`/api/poll/${pollId}/vote`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ option_index: optionIndex }),
    });
  },
};
