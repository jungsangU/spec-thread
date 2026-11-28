import { FormEvent, useEffect, useState } from "react";
import { FolderOpen, Palette, ShieldCheck } from "lucide-react";
import { Button } from "./components/button";

type Account = { id: string; username: string; is_pm: number };
type Registration = { project_id: string; label: string; username: string; approved_at: string | null };
type Project = { project_id: string; label: string | null };

async function request<T>(path: string, method = "GET", data?: unknown) {
  const reply = await fetch(path, {
    method,
    headers: data === undefined ? undefined : { "Content-Type": "application/json" },
    body: data === undefined ? undefined : JSON.stringify(data),
  });
  if (!reply.ok) throw new Error(String(reply.status));
  return reply.json() as Promise<T>;
}

export function Settings({ projects, pm, appearance, refresh }: { projects: Project[]; pm: boolean; appearance: number | null; refresh: () => void }) {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [requests, setRequests] = useState<Registration[]>([]);
  const [token, setToken] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [section, setSection] = useState<"projects" | "access" | "appearance">("projects");
  const [accessAction, setAccessAction] = useState("member");

  async function load() {
    setRequests(await request<Registration[]>("/api/registration-requests"));
    if (pm) setAccounts(await request<Account[]>("/api/users"));
  }
  useEffect(() => { void load().catch(() => setError("설정을 불러올 수 없습니다.")); }, [pm]);

  async function run(action: () => Promise<unknown>) {
    setError(""); setMessage(""); setToken("");
    try { await action(); await load(); refresh(); setMessage("저장했습니다."); }
    catch { setError("설정을 저장할 수 없습니다. 입력값과 권한을 확인해 주세요."); }
  }

  function register(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const id = String(data.get("id"));
    void run(() => request(pm ? `/api/projects/${id}` : `/api/registration-requests/${id}`,
      pm ? "PUT" : "POST", { label: data.get("label") }));
  }

  function createAccount(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    void run(async () => {
      await request("/api/users", "POST", { username: data.get("username"), password: data.get("password") });
      form.reset();
    });
  }

  function changeAccess(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const base = `/api/projects/${data.get("project")}`;
    const account = data.get("account");
    const action = accessAction;
    if (action === "publisher" && !confirm("기존 발행 토큰을 폐기하고 새 토큰을 발급할까요?")) return;
    void run(async () => {
      if (action === "member") await request(`${base}/members/${account}`, "PUT");
      if (action === "link") await request(`${base}/developers/${data.get("profile")}/${account}`, "PUT");
      if (action === "publisher") {
        const result = await request<{ token: string }>(`${base}/publisher/${account}`, "PUT");
        setToken(result.token);
      }
    });
  }

  function lifecycle(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const base = `/api/projects/${data.get("project")}`;
    const state = data.get("state");
    if (state === "delete") {
      const identifier = prompt("영구 삭제할 보관 프로젝트의 UUID를 입력하세요.");
      if (identifier) void run(() => request(base, "DELETE", { project_id: identifier.trim() }));
    } else {
      void run(() => request(base + "/lifecycle", "PUT", { state }));
    }
  }

  return <div className="settings-grid">
    <nav className="settings-nav" aria-label="설정 항목">
      <Button variant="ghost" type="button" aria-pressed={section === "projects"} onClick={() => setSection("projects")}><FolderOpen aria-hidden="true" />프로젝트</Button>
      {pm && <Button variant="ghost" type="button" aria-pressed={section === "access"} onClick={() => setSection("access")}><ShieldCheck aria-hidden="true" />계정과 권한</Button>}
      <Button variant="ghost" type="button" aria-pressed={section === "appearance"} onClick={() => setSection("appearance")}><Palette aria-hidden="true" />캐릭터</Button>
    </nav>
    {error && <p role="alert">{error}</p>}
    {message && <p role="status">{message}</p>}
    {section === "appearance" && <section className="panel">
      <h2>사무실 캐릭터</h2>
      <div className="person-buttons">{Array.from({ length: 8 }, (_, index) =>
        <button type="button" key={index} aria-label={`캐릭터 ${index + 1}`} aria-pressed={appearance === index}
          onClick={() => void run(() => request("/api/session/appearance", "PUT", { appearance: index }))}>
          <span aria-hidden="true" className="avatar" style={{ backgroundPosition: `${index % 4 * 100 / 3}% ${Math.floor(index / 4) * 50}%` }} />
        </button>)}</div>
    </section>}
    {section === "projects" && <section className="panel">
      <h2>{pm ? "프로젝트 등록" : "프로젝트 등록 요청"}</h2>
      {pm && <p>로컬 앱 폴더에서 <code>./specthread connect</code>를 실행해 프로젝트를 연결할 수 있습니다.</p>}
      <p>이 화면에서 등록하려면 앱 프로젝트 폴더에서 <code>python3 .specify/sdd-core project-id</code>로 UUID를 확인하세요.</p>
      <form onSubmit={register}>
        <label>프로젝트 UUID<input name="id" required /></label>
        <label>프로젝트 이름<input name="label" required maxLength={120} /></label>
        <div className="form-actions"><Button>{pm ? "등록" : "등록 요청"}</Button></div>
      </form>
      {requests.map((row) => <div className="registration" key={row.project_id}>
        <span>{row.label} · {row.username}</span>
        {row.approved_at ? <span>등록 완료</span> : pm
          ? <button type="button" onClick={() => void run(() => request(`/api/registration-requests/${row.project_id}`, "PUT"))}>등록 승인</button>
          : <span>검토 대기</span>}
      </div>)}
    </section>}
    {pm && section === "access" && <>
      <section className="panel">
        <h2>사용자 계정 추가</h2>
        <form onSubmit={createAccount}>
          <label>아이디<input name="username" required maxLength={100} /></label>
          <label>초기 비밀번호 (4~512자)<input name="password" type="password" autoComplete="new-password" required minLength={4} maxLength={512} /></label>
          <div className="form-actions"><Button>계정 추가</Button></div>
        </form>
      </section>
      <section className="panel">
        <h2>프로젝트 접근과 발행 권한</h2>
        <form onSubmit={changeAccess}>
          <label>프로젝트<select name="project" required>{projects.map((project) =>
            <option key={project.project_id} value={project.project_id}>{project.label || project.project_id}</option>)}</select></label>
          <label>사용자<select name="account" required>{accounts.map((account) =>
            <option key={account.id} value={account.id}>{account.username}</option>)}</select></label>
          <label>작업<select value={accessAction} onChange={(event) => setAccessAction(event.target.value)}>
            <option value="member">프로젝트 멤버 추가</option><option value="link">개발자 프로필 연결</option>
            <option value="publisher">Publisher 지정 및 토큰 발급</option>
          </select></label>
          {accessAction === "link" && <label>로컬 개발자 UUID<input name="profile" required /></label>}
          <div className="form-actions"><Button disabled={!projects.length || !accounts.length}>적용</Button></div>
        </form>
        {token && <label>새 발행 토큰<input value={token} readOnly autoComplete="off" /><span>로컬에서 발행 명령을 실행할 때 터미널에 이 토큰을 입력하세요.</span></label>}
      </section>
    </>}
    {pm && section === "projects" && <>
      <section className="panel">
        <h2>프로젝트 연결 및 보관</h2>
        <form onSubmit={lifecycle}>
          <label>프로젝트<select name="project" required>{projects.map((project) =>
            <option key={project.project_id} value={project.project_id}>{project.label || project.project_id}</option>)}</select></label>
          <label>작업<select name="state"><option value="connected">연결</option><option value="disconnected">연결 해제</option>
            <option value="archived">보관</option><option value="delete">보관 프로젝트 영구 삭제</option></select></label>
          <div className="form-actions"><Button disabled={!projects.length}>적용</Button></div>
        </form>
      </section>
    </>}
  </div>;
}
