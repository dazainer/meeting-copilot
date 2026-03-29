const API = "http://localhost:8000";

export interface Meeting {
  id: string;
  title: string;
  uploaded_at: string;
  action_item_count: number;
}

export interface MeetingDetail {
  id: string;
  title: string;
  raw_transcript: string;
  uploaded_at: string;
  duration_minutes: number | null;
  participant_count: number | null;
  chunks: Chunk[];
  action_items: ActionItem[];
}

export interface Chunk {
  id: string;
  chunk_index: number;
  content: string;
  start_char: number;
  end_char: number;
}

export interface ActionItem {
  id: string;
  meeting_id: string;
  assignee: string | null;
  task: string;
  deadline: string | null;
  priority: string;
  status: string;
  source_chunk_id: string | null;
  extracted_at: string;
}

export interface IngestResponse {
  meeting_id: string;
  chunk_count: number;
  action_item_count: number;
}

export interface SearchResult {
  chunk_id: string;
  meeting_id: string;
  meeting_title: string;
  content: string;
  similarity: number;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
}

export async function uploadMeeting(
  title: string,
  transcript: string
): Promise<IngestResponse> {
  const res = await fetch(`${API}/meetings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, transcript }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function listMeetings(): Promise<Meeting[]> {
  const res = await fetch(`${API}/meetings`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getMeeting(id: string): Promise<MeetingDetail> {
  const res = await fetch(`${API}/meetings/${id}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function searchMeetings(
  query: string,
  top_k = 5
): Promise<SearchResponse> {
  const res = await fetch(`${API}/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, top_k }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function listActions(): Promise<ActionItem[]> {
  const res = await fetch(`${API}/actions`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function updateAction(
  id: string,
  update: { status?: string; priority?: string }
): Promise<ActionItem> {
  const res = await fetch(`${API}/actions/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(update),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
