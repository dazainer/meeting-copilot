import { useEffect, useState } from "react";
import { listMeetings } from "../api";
import type { Meeting } from "../api";

export default function MeetingList({
  onSelect,
}: {
  onSelect: (id: string) => void;
}) {
  const [meetings, setMeetings] = useState<Meeting[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    listMeetings()
      .then(setMeetings)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="muted">Loading meetings...</p>;
  if (!meetings.length) return <p className="muted">No meetings uploaded yet.</p>;

  return (
    <div className="panel">
      <h2>Meetings</h2>
      <table>
        <thead>
          <tr>
            <th>Title</th>
            <th>Uploaded</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {meetings.map((m) => (
            <tr
              key={m.id}
              className="clickable-row"
              onClick={() => onSelect(m.id)}
            >
              <td>{m.title}</td>
              <td>{new Date(m.uploaded_at).toLocaleDateString()}</td>
              <td>{m.action_item_count}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
