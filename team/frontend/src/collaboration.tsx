import { FormEvent, useEffect, useState } from "react";
import { Button } from "./components/button";

type Entry = {
  id: string; kind: "comment" | "note"; author_id: string; username: string;
  body: string; parent: string | null; deleted_at: string | null;
};
type State = {
  withdrawn: boolean; bookmarked: boolean; acknowledged: boolean; can_acknowledge: boolean;
  actor: string; entries: Entry[];
};

async function request<T>(url: string, method = "GET", body?: unknown): Promise<T> {
  const result = await fetch(url, {
    method, headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!result.ok) throw new Error(String(result.status));
  return result.json() as Promise<T>;
}

export function Collaboration({ project, work }: { project: string; work: string }) {
  const prefix = `/api/projects/${project}/collaboration`;
  const url = `${prefix}/work_item/${work}`;
  const [state, setState] = useState<State>();
  const [reply, setReply] = useState<Entry>();
  const [edit, setEdit] = useState<Entry>();
  const [text, setText] = useState("");
  const [participants, setParticipants] = useState<{ id: string; username: string }[]>([]);
  const [mentions, setMentions] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [note, setNote] = useState(false);
  const [working, setWorking] = useState(false);
  useEffect(() => {
    let cancelled = false;
    request<State>(url).then((result) => { if (!cancelled) setState(result); })
      .catch(() => { if (!cancelled) setError("협업 기록을 불러올 수 없습니다."); });
    request<{ id: string; username: string }[]>(`${prefix}/participants`)
      .then((result) => { if (!cancelled) setParticipants(result); }).catch(() => {});
    return () => { cancelled = true; };
  }, [prefix, url]);

  async function change(operation: () => Promise<unknown>) {
    if (working) return;
    setWorking(true);
    try {
      await operation();
      setState(await request<State>(url));
      setError("");
    } catch {
      setError("변경을 저장할 수 없습니다.");
    } finally {
      setWorking(false);
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!text.trim()) return;
    await change(async () => {
      if (edit) await request(`${prefix}/comments/${edit.id}`, "PATCH", { body: text });
      else await request(`${url}/comments`, "POST", { body: text, kind: note ? "note" : "comment", parent: reply?.id ?? null, mentions: note ? [] : mentions });
      setText(""); setEdit(undefined); setReply(undefined); setNote(false); setMentions([]);
    });
  }

  return <section className="collaboration">
    <h3>협업</h3>
    {error && <p role="alert">{error}</p>}
    {state && <>
      {state.withdrawn && <p>취소된 발행의 기록입니다.</p>}
      <div className="actions">
        <button type="button" disabled={working} aria-pressed={state.bookmarked}
          onClick={() => void change(() => request(`${url}/bookmark?active=${!state.bookmarked}`, "PUT"))}>
          {state.bookmarked ? "북마크 해제" : "북마크"}
        </button>
        {state.can_acknowledge && !state.acknowledged && !state.withdrawn && <button type="button" disabled={working}
          onClick={() => void change(() => request(`${prefix}/acknowledgements`, "POST", { items: [work] }))}>PM 확인</button>}
        {state.acknowledged && <span>PM 확인 완료</span>}
      </div>
      {state.entries.map((entry) => <article key={entry.id} className={`entry ${entry.parent ? "reply" : ""}`}>
        <strong>{entry.kind === "note" ? "PM 전용 메모" : entry.username}</strong>
        <p>{entry.deleted_at ? "삭제된 댓글" : entry.body}</p>
        {!entry.deleted_at && <div className="actions">
          {entry.kind === "comment" && <button type="button" onClick={() => { setReply(entry); setEdit(undefined); setNote(false); setText(""); }}>답글</button>}
          {entry.author_id === state.actor && <>
            <button type="button" onClick={() => { setEdit(entry); setReply(undefined); setText(entry.body); }}>수정</button>
            <button type="button" disabled={working} onClick={() => {
              if (confirm("댓글을 삭제할까요?")) void change(() => request(`${prefix}/comments/${entry.id}`, "DELETE"));
            }}>삭제</button>
          </>}
        </div>}
      </article>)}
      <form onSubmit={submit}>
        <label>{edit ? "댓글 수정" : reply ? `${reply.username}에게 답글` : note ? "PM 전용 메모" : "댓글"}
          <textarea value={text} onChange={(event) => setText(event.target.value)} maxLength={12000} required />
        </label>
        {!note && !edit && participants.length > 0 && <details><summary>멘션 추가</summary>
          <label>알림을 받을 사용자<select multiple value={mentions}
            onChange={(event) => setMentions(Array.from(event.target.selectedOptions, (option) => option.value))}>
            {participants.map((person) => <option value={person.id} key={person.id}>{person.username}</option>)}
          </select></label>
        </details>}
        <div className="actions">
          <Button className="primary" disabled={working}>저장</Button>
          {state.can_acknowledge && !reply && !edit && <button type="button" aria-pressed={note} onClick={() => setNote(!note)}>PM 전용 메모</button>}
          {(reply || edit) && <button type="button" onClick={() => { setReply(undefined); setEdit(undefined); setText(""); }}>취소</button>}
        </div>
      </form>
    </>}
  </section>;
}
