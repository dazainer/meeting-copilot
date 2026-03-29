import { useState } from "react";
import UploadPanel from "./components/UploadPanel";
import SearchBar from "./components/SearchBar";
import MeetingList from "./components/MeetingList";
import MeetingDetail from "./components/MeetingDetail";
import ActionItemsTable from "./components/ActionItemsTable";
import "./App.css";

type View = "upload" | "search" | "meetings" | "actions" | "meeting-detail";

const NAV_ITEMS: { key: View; label: string }[] = [
  { key: "upload", label: "Upload" },
  { key: "search", label: "Search" },
  { key: "meetings", label: "Meetings" },
  { key: "actions", label: "Action Items" },
];

export default function App() {
  const [view, setView] = useState<View>("upload");
  const [selectedMeeting, setSelectedMeeting] = useState<string | null>(null);

  function handleSelectMeeting(id: string) {
    setSelectedMeeting(id);
    setView("meeting-detail");
  }

  return (
    <div className="app">
      <nav className="sidebar">
        <div className="logo">Meeting Copilot</div>
        {NAV_ITEMS.map((item) => (
          <button
            key={item.key}
            className={`nav-btn ${view === item.key ? "active" : ""}`}
            onClick={() => setView(item.key)}
          >
            {item.label}
          </button>
        ))}
      </nav>
      <main className="content">
        {view === "upload" && <UploadPanel />}
        {view === "search" && <SearchBar />}
        {view === "meetings" && (
          <MeetingList onSelect={handleSelectMeeting} />
        )}
        {view === "meeting-detail" && selectedMeeting && (
          <MeetingDetail
            meetingId={selectedMeeting}
            onBack={() => setView("meetings")}
          />
        )}
        {view === "actions" && <ActionItemsTable />}
      </main>
    </div>
  );
}
