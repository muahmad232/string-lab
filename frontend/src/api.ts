export type Algorithm = 'naive' | 'rabin_karp' | 'kmp';
export const ALGORITHMS = [
  { id: 'naive' as Algorithm, name: 'Naïve', color: '#d58b43', time: 'O(nm)', space: 'O(1)', description: 'Try every alignment. Compare until a mismatch.' },
  { id: 'rabin_karp' as Algorithm, name: 'Rabin–Karp', color: '#8f71d1', time: 'O(nm)', space: 'O(1)', description: 'Roll a hash, then verify each candidate.' },
  { id: 'kmp' as Algorithm, name: 'KMP', color: '#22866a', time: 'O(n + m)', space: 'O(m)', description: 'Reuse prefixes. Never backtrack on the text.' },
];
export const FAMILIES = [
  ['natural_english', 'English prose'], ['random_sigma2', 'Binary alphabet'],
  ['random_sigma4', 'DNA alphabet'], ['random_sigma26', '26-letter alphabet'],
  ['adverse_unary', 'Adverse repetition'], ['repeated_prefix', 'Repeated prefixes'],
];
export const nameOf = (id: string) => ALGORITHMS.find(a => a.id === id)?.name ?? id;
export const colorOf = (id: string) => ALGORITHMS.find(a => a.id === id)?.color ?? '#22866a';
export const familyName = (id: string) => FAMILIES.find(f => f[0] === id)?.[1] ?? id;
export const number = (value: number) => value.toLocaleString();
export const milliseconds = (value: number) => value < 0.001 ? '< 0.001' : value.toFixed(value < 1 ? 4 : 2);

export type RunResult = {
  algorithm: Algorithm; status: 'completed' | 'skipped' | 'timeout' | 'error';
  reason?: string; runtime_ms: number; min_ms: number; max_ms: number; repeats: number;
  match_count: number; matches: number[]; matches_truncated: boolean; validated: boolean;
  ground_truth_validated?: boolean; peak_memory_bytes: number | null;
  metrics: { comparisons: number; prefix_comparisons: number; scan_comparisons: number; hash_hits: number | null; spurious_hits: number | null } | null;
};
export type Comparison = {
  source: 'live'; text_length: number; pattern_length: number; pattern: string;
  text_preview: string; results: RunResult[]; fastest: Algorithm | null; all_completed: boolean;
  environment: { python: string; system: string };
};
export type TraceEvent = { kind: string; text_index: number; pattern_index: number; alignment: number; message: string; matches: number[]; window_hash?: number; pattern_hash?: number };
export type Trace = { events: TraceEvent[]; prefix: number[]; text: string; pattern: string; matches: number[]; validated: boolean };
export type TimingRow = { experiment: string; family: string; outcome: string; n: number; m: number; algorithm: Algorithm; median_time_ms: number; min_time_ms: number; max_time_ms: number; repeats_done: number; capped: boolean };
export type Dataset = { family: string; n: number; m: number; outcome: 'successful' | 'unsuccessful'; seed: number };

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? '').trim().replace(/\/+$/, '');
export const apiUrl = (path: string) => `${API_BASE}/api${path}`;
export const apiDocsUrl = `${API_BASE}/docs`;

export async function api<T>(path: string, body?: unknown): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 120_000);
  try {
    const response = await fetch(apiUrl(path), {
      method: body === undefined ? 'GET' : 'POST',
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body), signal: controller.signal,
    });
    const result = await response.json();
    if (!response.ok) {
      const detail = typeof result.detail === 'string' ? result.detail : Array.isArray(result.detail) ? result.detail.map((d: { msg: string }) => d.msg).join(' ') : 'Request failed.';
      throw new Error(detail);
    }
    return result;
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw new Error('The request took too long. Try a smaller input.');
    if (error instanceof TypeError) throw new Error('Cannot reach the API. It may be waking up; try again shortly.');
    throw error;
  } finally { clearTimeout(timer); }
}
