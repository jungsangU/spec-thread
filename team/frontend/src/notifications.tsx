import { useEffect, useState } from "react";
import { Collaboration } from "./collaboration";

type Notice = { comment_id: string; project_id: string; target_id: string; target_kind: string; read_at: string | null; created_at: string };

export function Notifications() {
  const [notices, setNotices] = useState<Notice[]>([]);
  const [selected, setSelected] = useState<Notice>();
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("/api/notifications").then(async (response) => {
      if (!response.ok) throw new Error("notifications");
      setNotices(await response.json() as Notice[]);
    }).catch(() => setError("알림을 불러올 수 없습니다."));
  }, []);

  async function show(notice: Notice) {
    setSelected(notice);
    if (notice.read_at) return;
    const result = await fetch(`/api/notifications/${notice.comment_id}`, { method: "PUT" });
    if (result.ok) {
      setNotices((rows) => rows.map((row) => row.comment_id === notice.comment_id ? { ...row, read_at: new Date().toISOString() } : row));
    } else {
      setError("알림 읽음 상태를 저장할 수 없습니다.");
    }
  }

  return <section className="panel">
    <h2>멘션 알림</h2>
    {error && <p role="alert">{error}</p>}
    {!notices.length && <p>받은 알림이 없습니다.</p>}
    <ul>{notices.map((notice) => <li key={notice.comment_id} className="publication">
      <button onClick={() => void show(notice)}>{notice.read_at ? "멘션 확인" : "새 멘션"} · {new Date(notice.created_at).toLocaleString("ko-KR")}</button>
    </li>)}</ul>
    {selected && selected.target_kind === "work_item" &&
      <Collaboration key={selected.comment_id} project={selected.project_id} work={selected.target_id} />}
  </section>;
}
