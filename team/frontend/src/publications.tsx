import { useEffect, useState } from "react";

type HistoryEntry = {
  id: string; parent: string | null; published_at: string; message: string | null;
  revision: number; publisher: string; active: number;
};

type History = { head: string | null; revision: number; history: HistoryEntry[] };

export function PublicationList({ project, name, pm, refresh }: {
  project: string; name: string; pm: boolean; refresh: () => void;
}) {
  const [history, setHistory] = useState<History>();
  const [error, setError] = useState("");
  const [working, setWorking] = useState(false);
  const base = `/api/projects/${project}`;

  async function load() {
    const result = await fetch(base + "/publications");
    if (!result.ok) throw new Error("history");
    setHistory(await result.json() as History);
  }
  useEffect(() => { void load().catch(() => setError("발행 이력을 불러올 수 없습니다.")); }, [base]);

  async function restore(target: string | null, prompt: string) {
    if (!history || !confirm(prompt)) return;
    setWorking(true);
    try {
      const response = await fetch(base + "/restorations", { method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ head: target, revision: history.revision }),
      });
      if (!response.ok) throw new Error("restore");
      await load();
      refresh();
      setError("");
    } catch { setError("복원에 실패했습니다. 화면을 새로고침하고 최신 발행 상태를 확인해 주세요."); }
    finally { setWorking(false); }
  }

  return <section className="panel publication-history">
    <h2>{name}</h2>
    {error && <p role="alert">{error}</p>}
    {history?.history.length === 0 && <p>발행 기록이 없습니다.</p>}
    {history?.history.map((entry) => <article className="publication" key={entry.id}>
      <strong>{entry.message || `발행 ${entry.revision}`}</strong>
      <p>{entry.publisher} · {new Date(entry.published_at).toLocaleString("ko-KR")}{entry.active ? "" : " · 취소됨"}</p>
      {pm && entry.active === 1 && entry.id === history.head && <button disabled={working}
        onClick={() => void restore(entry.parent, "가장 최근 발행을 취소할까요?")}>최근 발행 취소</button>}
      {pm && entry.active === 1 && entry.id !== history.head && <button disabled={working}
        onClick={() => void restore(entry.id, "이 시점으로 복원하고 이후 발행을 취소할까요?")}>이 시점으로 복원</button>}
    </article>)}
  </section>;
}
