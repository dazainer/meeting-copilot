import { useEffect, useState } from "react";
import { getMeeting, updateAction } from "../api";
import type { MeetingDetail as MeetingDetailType } from "../api";

const STATUS_OPTIONS = ["pending", "in_progress", "done"];

export default function MeetingDetail({
  meetingId,
  onBack,
}: {
  meetingId: string;
  onBack: () => void;
}) {
  const [meeting, setMeeting] = useState<MeetingDetailType | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    getMeeting(meetingId)
      .then(setMeeting)
      .finally(() => setLoading(false));
  }, [meetingId]);

  async function handleStatusChange(actionId: string, status: string) {
    const updated = await updateAction(actionId, { status });
    setMeeting((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        action_items: prev.action_items.map((a) =>
          a.id === actionId ? { ...a, status: updated.status } : a
        ),
      };
    });
  }

  if (loading) return <p className="muted">Loading...</p>;
  if (!meeting) return <p className="muted">Meeting not found.</p>;

  return (
    <div className="panel">
      <button className="back-btn" onClick={onBack}>
        &larr; Back to meetings
      </button>
      <h2>{meeting.title}</h2>
      <p className="muted">
        Uploaded {new Date(meeting.uploaded_at).toLocaleString()} &middot;{" "}
        {meeting.chunks.length} chunks &middot;{" "}
        {meeting.action_items.length} action items
      </p>

      {meeting.action_items.length > 0 && (
        <>
          <h3>Action Items</h3>
          <table>
            <thead>
              <tr>
                <th>Assignee</th>
                <th>Task</th>
                <th>Deadline</th>
                <th>Priority</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {meeting.action_items.map((a) => (
                <tr key={a.id}>
                  <td>{a.assignee || "—"}</td>
                  <td>{a.task}</td>
                  <td>{a.deadline || "—"}</td>
                  <td>
                    <span className={`badge badge-${a.priority}`}>
                      {a.priority}
                    </span>
                  </td>
                  <td>
                    <select
                      value={a.status}
                      onChange={(e) =>
                        handleStatusChange(a.id, e.target.value)
                      }
                    >
                      {STATUS_OPTIONS.map((s) => (
                        <option key={s} value={s}>
                          {s.replace("_", " ")}
                        </option>
                      ))}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      <h3>Transcript</h3>
      <pre className="transcript">{meeting.raw_transcript}</pre>
    </div>
  );
}
