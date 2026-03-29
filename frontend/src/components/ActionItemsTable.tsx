import { useEffect, useState } from "react";
import { listActions, updateAction } from "../api";
import type { ActionItem } from "../api";

const STATUS_OPTIONS = ["pending", "in_progress", "done"];

export default function ActionItemsTable() {
  const [items, setItems] = useState<ActionItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<string>("all");

  useEffect(() => {
    listActions()
      .then(setItems)
      .finally(() => setLoading(false));
  }, []);

  async function handleStatusChange(id: string, status: string) {
    const updated = await updateAction(id, { status });
    setItems((prev) =>
      prev.map((a) => (a.id === id ? { ...a, status: updated.status } : a))
    );
  }

  const filtered =
    filter === "all" ? items : items.filter((a) => a.status === filter);

  if (loading) return <p className="muted">Loading action items...</p>;

  return (
    <div className="panel">
      <h2>Action Items</h2>
      <div className="filter-row">
        <label>Filter: </label>
        {["all", ...STATUS_OPTIONS].map((s) => (
          <button
            key={s}
            className={`filter-btn ${filter === s ? "active" : ""}`}
            onClick={() => setFilter(s)}
          >
            {s === "all" ? "All" : s.replace("_", " ")}
            {s !== "all" && (
              <span className="filter-count">
                {items.filter((a) => a.status === s).length}
              </span>
            )}
          </button>
        ))}
      </div>
      {!filtered.length ? (
        <p className="muted">No action items found.</p>
      ) : (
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
            {filtered.map((a) => (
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
      )}
    </div>
  );
}
