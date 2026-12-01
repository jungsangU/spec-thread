import { FormEvent, useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import { ArrowRight, Bell, Check, ChevronRight, ClipboardList, FolderOpen, House, Layers3, LayoutDashboard, LogOut, Search, Settings2, UserRound, UsersRound } from "lucide-react";
import { Collaboration } from "./collaboration";
import { PublicationList } from "./publications";
import { Notifications } from "./notifications";
import { Button } from "./components/button";
import { Settings } from "./settings";
import { Avatar, Office } from "./office";
import "./style.css";

type Project = { project_id: string; label: string | null; head: string | null; published_at: string | null };
type Developer = { id: string; name: string; appearance?: number | null };
type DisplayDeveloper = Developer & { profileId: string; originalName: string; nickname: string | null };
type Work = {
  id: string;
  developer?: Developer;
  started_at?: string;
  completed_at?: string;
  actual_features: string[];
  request_context?: Record<string, string>;
  development_context?: Record<string, string>;
  validation: { status: string; gates: { id: string; status: string }[] };
};
type Publication = { publisher: string; published_at: string };
type RecordRow = { kind: string; id: string; content: Record<string, unknown>; developer_account?: string; developer_nickname?: string | null; developer_appearance?: number | null; acknowledged?: boolean; publication?: Publication; project: Project };
type WorkRow = Omit<Work, "developer"> & { developer?: DisplayDeveloper; project: Project; acknowledged?: boolean; publication?: Publication };
type View = "Home" | "Dashboard" | "Projects" | "Developers" | "Publications" | "Settings" | "Search" | "알림";
type Session = { id: string; is_pm: boolean; appearance: number | null };
const navigation = [
  { view: "Home", label: "사무실", icon: House }, { view: "Dashboard", label: "개발 이력", icon: LayoutDashboard },
  { view: "Projects", label: "프로젝트", icon: FolderOpen }, { view: "Developers", label: "개발자", icon: UsersRound },
  { view: "Publications", label: "발행 기록", icon: ClipboardList }, { view: "Settings", label: "설정", icon: Settings2 },
] as const;
const names: Record<string, string> = {
  background: "개발 배경", objective: "목적", requirements: "요구사항", constraints: "제약조건",
  direction: "개발 방향", decisions: "설계 판단", changes: "변경 내용",
  special_logic_changes: "특이 로직", outcome: "개발 결과", unresolved: "미해결 사항",
};

async function api<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error(String(response.status));
  return response.json() as Promise<T>;
}

async function recordsFor(project: Project, query = "") {
  const all: RecordRow[] = [];
  let from = 0;
  while (true) {
    const rows = await api<Omit<RecordRow, "project">[]>(
      `/api/projects/${project.project_id}/records?offset=${from}&query=${encodeURIComponent(query)}`,
    );
    all.push(...rows.map((row) => ({ ...row, project })));
    if (rows.length < 100) return all;
    from += rows.length;
  }
}

function formatDate(value: string | null | undefined) {
  return value ? new Intl.DateTimeFormat("ko", { dateStyle: "medium", timeStyle: "short" }).format(new Date(value)) : "기록 없음";
}

function projectName(project: Project) {
  return project.label || `프로젝트 ${project.project_id.slice(0, 8)}`;
}

function workRow(row: RecordRow): WorkRow {
  const work = row.content as unknown as Work;
  const developer = work.developer && {
    id: row.developer_account || `${row.project.project_id}:${work.developer.id}`,
    profileId: work.developer.id,
    originalName: work.developer.name,
    name: row.developer_nickname || work.developer.name,
    nickname: row.developer_nickname ?? null,
    appearance: row.developer_appearance,
  };
  return { ...work, developer, project: row.project, acknowledged: row.acknowledged, publication: row.publication };
}

function workTitle(work: Work) {
  return work.request_context?.objective || work.development_context?.objective || work.development_context?.outcome || `Work Item ${work.id.slice(0, 8)}`;
}

function completedSince(work: Work, date: Date) {
  return work.completed_at !== undefined && new Date(work.completed_at).getTime() >= date.getTime();
}

function WorkDetails({ work, preview = false }: { work: WorkRow; preview?: boolean }) {
  const [open, setOpen] = useState(false);
  const requestKeys = ["background", "objective", "requirements", "constraints"];
  const initial = work.request_context ?? Object.fromEntries(Object.entries(work.development_context ?? {}).filter(([key]) => requestKeys.includes(key)));
  const implementation = Object.entries(work.development_context ?? {}).filter(([key, value]) => initial[key] !== value);
  const start = Object.entries(initial);
  const implementationPreview = work.development_context?.direction ?? work.development_context?.changes ?? work.development_context?.outcome;
  const display = (entries: [string, string][]) => entries.map(([key, value]) =>
    <div key={key}><dt>{names[key] ?? key}</dt><dd>{value}</dd></div>,
  );
  return <details className="work-details" onToggle={(event) => setOpen(event.currentTarget.open)}>
    <summary>
      {work.developer ? <Avatar person={work.developer} /> : <span className="unknown-avatar"><UserRound aria-hidden="true" size={18} /></span>}
      <span className="work-heading"><strong>{workTitle(work)}</strong><small>{work.developer?.name ?? "수행자 미기록"} · {formatDate(work.completed_at)}</small>
        {preview && !open && <span className="work-preview">
          {initial.requirements && <span><b>요구사항</b> {initial.requirements}</span>}
          {implementationPreview && <span><b>구현</b> {implementationPreview}</span>}
        </span>}
      </span>
      <ChevronRight className="work-chevron" aria-hidden="true" size={16} />
    </summary>
    <dl className="work-meta">
      <div><dt>프로젝트</dt><dd>{projectName(work.project)}</dd></div>
      <div><dt>개발 수행자</dt><dd>{work.developer?.name ?? "수행자 미기록"}</dd>
        {work.developer?.nickname && <dd>발행 당시 이름 {work.developer.originalName}</dd>}</div>
      <div><dt>개발 시작</dt><dd>{formatDate(work.started_at)}</dd></div>
      {work.publication && <div><dt>발행자</dt><dd>{work.publication.publisher} · {formatDate(work.publication.published_at)}</dd></div>}
    </dl>
    <div className="work-context">
      <section><h3><ClipboardList aria-hidden="true" size={17} />요청 배경과 요구사항</h3>
        {start.length ? <dl>{display(start)}</dl> : <p>시작 맥락이 기록되지 않은 작업입니다.</p>}</section>
      <section><h3><Layers3 aria-hidden="true" size={17} />구현 방식과 결과</h3>
        {implementation.length ? <dl>{display(implementation)}</dl> : <p>구현 맥락이 기록되지 않은 작업입니다.</p>}</section>
    </div>
    <div className="work-verification"><strong>공식 검증</strong> {work.validation.status}{work.validation.gates.map((gate) => <span className="gate" key={gate.id}>{gate.id} · {gate.status}</span>)}</div>
    {open && <Collaboration project={work.project.project_id} work={work.id} />}
  </details>;
}


function NicknameForm({ nickname, save }: { nickname: string | null; save: (nickname: string) => Promise<void> }) {
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const value = String(new FormData(event.currentTarget).get("nickname") ?? "");
    setPending(true);
    setMessage("");
    setFailed(false);
    try {
      await save(value);
      setMessage(value.trim() ? "닉네임을 저장했습니다." : "발행된 개발자 이름을 표시합니다.");
    } catch {
      setFailed(true);
      setMessage("닉네임을 저장하지 못했습니다. 다시 시도해 주세요.");
    } finally {
      setPending(false);
    }
  }
  return <form className="nickname-form" onSubmit={submit}>
    <label>팀 표시 닉네임<input name="nickname" maxLength={80} defaultValue={nickname ?? ""} placeholder="비워두면 발행된 이름 표시" disabled={pending} /></label>
    <Button type="submit" disabled={pending}>닉네임 저장</Button>
    {message && <p role={failed ? "alert" : "status"}>{message}</p>}
  </form>;
}

function App() {
  const [session, setSession] = useState<Session>();
  const signed = Boolean(session);
  const [loginError, setLoginError] = useState("");
  const [view, setView] = useState<View>("Home");
  const [projects, setProjects] = useState<Project[]>([]);
  const [records, setRecords] = useState<RecordRow[]>([]);
  const [matched, setMatched] = useState<RecordRow[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [filter, setFilter] = useState("");
  const [developerFilter, setDeveloperFilter] = useState("");
  const [featureFilter, setFeatureFilter] = useState("");
  const [knowledgeFilter, setKnowledgeFilter] = useState("");
  const [period, setPeriod] = useState("");
  const [review, setReview] = useState("");
  const [selectedWork, setSelectedWork] = useState<string[]>([]);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [celebrations, setCelebrations] = useState<string[]>([]);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    api<Session>("/api/session").then(setSession).catch(() => {});
  }, []);

  useEffect(() => {
    if (!signed) return;
    let ignored = false;
    let currentHeads: string | null = null;
    let seen = new Set<string>();
    async function refresh() {
      try {
        const next = await api<Project[]>("/api/projects");
        const heads = JSON.stringify(next.map((project) => [project.project_id, project.head]));
        if (ignored || heads === currentHeads) return;
        const rows = (await Promise.all(next.map((project) => recordsFor(project)))).flat();
        if (ignored) return;
        const workKey = (row: RecordRow) => `${row.project.project_id}:${row.id}`;
        const latest = new Set(rows.filter((row) => row.kind === "work_item").map(workKey));
        if (currentHeads !== null) {
          const changed = rows.filter((row) => row.kind === "work_item" && !seen.has(workKey(row)));
          const people = changed.map((row) => workRow(row).developer?.id).filter((id): id is string => Boolean(id));
          setCelebrations(people);
        }
        currentHeads = heads;
        seen = latest;
        setProjects(next);
        setRecords(rows);
        setError("");
      } catch (reason) {
        if (!ignored) {
          if ((reason as Error).message === "401") setSession(undefined);
          else setError("발행 기록을 불러올 수 없습니다.");
        }
      }
    }
    refresh();
    const timer = window.setInterval(refresh, 12000);
    return () => { ignored = true; clearInterval(timer); };
  }, [signed, revision]);

  useEffect(() => {
    if (!celebrations.length) return;
    const timer = setTimeout(() => setCelebrations([]), 4200);
    return () => clearTimeout(timer);
  }, [celebrations]);

  const work = useMemo(() => records.filter((row) => row.kind === "work_item")
    .map(workRow)
    .sort((a, b) => (b.completed_at ?? "").localeCompare(a.completed_at ?? "")), [records]);
  const people = useMemo(() => {
    const developers = new Map<string, DisplayDeveloper>();
    for (const row of work) if (row.developer && !developers.has(row.developer.id)) developers.set(row.developer.id, row.developer);
    return [...developers.values()];
  }, [work]);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const monday = new Date(today);
  monday.setDate(today.getDate() - (today.getDay() + 6) % 7);
  const month = new Date(today.getFullYear(), today.getMonth(), 1);
  const since = period === "today" ? today : period === "week" ? monday : month;
  const todayCount = work.filter((entry) => completedSince(entry, today)).length;
  const person = people.find((entry) => entry.id === selected);
  const personWork = work.filter((entry) => entry.developer?.id === selected);
  const visibleWork = work.filter((row) =>
    (!filter || row.project.project_id === filter) && (!developerFilter || (developerFilter === "unrecorded" ? !row.developer : row.developer?.id === developerFilter)) &&
    (!featureFilter || row.actual_features.includes(featureFilter)) && (!period || completedSince(row, since)) &&
    (!review || Boolean(row.acknowledged) === (review === "checked")),
  );
  const keyFor = (row: WorkRow) => `${row.project.project_id}:${row.id}`;

  async function saveNickname(project: string, developer: DisplayDeveloper, nickname: string) {
    const result = await api<{ nickname: string | null }>(
      `/api/projects/${project}/developers/${developer.profileId}/nickname`,
      { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ nickname }) },
    );
    const apply = (rows: RecordRow[]) => rows.map((row) => row.kind === "work_item" && workRow(row).developer?.id === developer.id
      ? { ...row, developer_nickname: result.nickname } : row);
    setRecords(apply);
    setMatched(apply);
    setRevision((current) => current + 1);
  }

  async function acknowledgeSelected() {
    const groups = new Map<string, string[]>();
    for (const row of visibleWork.filter((entry) => selectedWork.includes(keyFor(entry)))) {
      const ids = groups.get(row.project.project_id) ?? [];
      groups.set(row.project.project_id, [...ids, row.id]);
    }
    const results = await Promise.allSettled([...groups].map(([project, items]) =>
      api(`/api/projects/${project}/collaboration/acknowledgements`, { method: "POST",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify({ items }) }),
    ));
    setSelectedWork([]);
    setRevision((current) => current + 1);
    if (results.some((result) => result.status === "rejected")) setError("일부 확인 기록을 저장할 수 없습니다.");
  }

  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      await api("/api/session", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: form.get("username"), password: form.get("password") }) });
      setSession(await api<Session>("/api/session"));
      setLoginError("");
    } catch {
      setLoginError("아이디와 비밀번호를 확인해 주세요.");
    }
  }

  async function logout() {
    await api("/api/session", { method: "DELETE" });
    setSession(undefined);
    setProjects([]);
    setRecords([]);
    setMatched([]);
    setSelected(null);
  }

  async function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!query.trim()) return;
    setView("Search");
    setFilter(""); setKnowledgeFilter(""); setFeatureFilter(""); setDeveloperFilter(""); setPeriod(""); setReview("");
    setMatched([]);
    try {
      const term = query.trim();
      setMatched((await Promise.all(projects.map(async (project) => {
        const [official, collaboration] = await Promise.all([
          recordsFor(project, term),
          api<Omit<RecordRow, "project">[]>(`/api/projects/${project.project_id}/collaboration/search?query=${encodeURIComponent(term)}`),
        ]);
        return [...official, ...collaboration.map((row) => ({ ...row, project }))];
      }))).flat());
      setError("");
    } catch { setError("검색 결과를 불러올 수 없습니다."); }
  }

  const latestPublication = projects.reduce<string | null>((latest, project) => {
    const timestamp = project.published_at;
    return timestamp && (!latest || Date.parse(timestamp) > Date.parse(latest)) ? timestamp : latest;
  }, null);

  if (!signed) return <main className="login">
    <div className="login-office" aria-hidden="true" />
    <form onSubmit={login}>
      <h1><Layers3 aria-hidden="true" />SpecThread Team</h1>
      <label>아이디<input name="username" autoComplete="username" required /></label>
      <label>비밀번호<input name="password" type="password" autoComplete="current-password" required /></label>
      <Button className="primary">로그인</Button>
      {loginError && <p role="alert">{loginError}</p>}
    </form>
  </main>;

  return <div className="layout">
    <aside className="sidebar">
      <button type="button" className="brand" onClick={() => { setView("Home"); setSelected(null); }}><span><Layers3 aria-hidden="true" size={19} /></span> SpecThread Team</button>
      <nav aria-label="주 메뉴">{navigation.map(({view: page, label, icon: Icon}) =>
        <button type="button" key={page} aria-current={view === page ? "page" : undefined} onClick={() => {
          setView(page); setSelected(null); setFilter(""); setKnowledgeFilter(""); setFeatureFilter("");
          setDeveloperFilter(""); setPeriod(""); setReview(""); setSelectedWork([]);
        }}><Icon aria-hidden="true" size={18} />{label}</button>,
      )}</nav>
      <button type="button" className="logout" onClick={() => void logout().catch(() => setError("로그아웃할 수 없습니다."))}><LogOut aria-hidden="true" size={16} />로그아웃</button>
    </aside>
    <main className="main">
      <header className="top">
        <h1>{view === "Home" ? "Living Team Office" : navigation.find((item) => item.view === view)?.label ?? (view === "Search" ? "검색" : view)}</h1>
        <div className="top-actions"><form role="search" onSubmit={search}><button aria-label="검색"><Search aria-hidden="true" size={17} /></button><input aria-label="통합 검색" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="발행 기록 검색" /></form>
          <Button type="button" variant="outline" size="icon" aria-label="알림" onClick={() => setView("알림")}><Bell aria-hidden="true" size={18} /></Button></div>
      </header>
      {error && <p role="alert" className="error">{error}</p>}
      {view === "Home" && <div className="office-grid">
        <section className="office-column">
          <figure className="office-frame">
          <Office people={people} selected={selected} celebrations={celebrations}
            counts={new Map(people.map((developer) => [developer.id,
              work.filter((entry) => entry.developer?.id === developer.id && completedSince(entry, today)).length]))}
            onSelect={(id) => setSelected(selected === id ? null : id)} />
          <figcaption className="caption"><span>발행 이력 재현</span><span>최근 발행 {formatDate(latestPublication)}</span></figcaption>
          </figure>
          {person && <section className="panel actor-detail" aria-label="개발자 요약">
            <Avatar person={person} /><div><h2>{person.name}</h2><p>오늘 {personWork.filter((entry) => completedSince(entry, today)).length}건 · 이번 주 {personWork.filter((entry) => completedSince(entry, monday)).length}건</p>
            <p>{[...new Set(personWork.map((entry) => projectName(entry.project)))].join(" · ")}</p></div>
            <button type="button" onClick={() => setView("Developers")}>개발자 상세</button>
          </section>}
        </section>
        <aside className="office-side">
          <section className="metrics panel" aria-label="발행 이력 통계"><div><span>오늘 완료</span><strong>{todayCount}<small>건</small></strong></div><div><span>참여 프로젝트</span><strong>{projects.length}<small>개</small></strong></div></section>
          <section className="panel recent">
            <div className="section-heading"><h2>최근 개발 결과</h2>{!!work.length && <Button type="button" variant="ghost" size="sm" onClick={() => setView("Dashboard")}>전체 보기<ArrowRight aria-hidden="true" size={15} /></Button>}</div>
            {work.slice(0, 5).map((entry) => <WorkDetails key={entry.id} work={entry} />)}
            {!work.length && <div className="office-empty">
              <p>발행된 완료 기록이 없습니다.</p>
              {session?.is_pm && !projects.length && <Button type="button" variant="outline" onClick={() => setView("Settings")}>프로젝트 연결</Button>}
            </div>}
          </section>
        </aside>
      </div>}
      {view === "Dashboard" && <section className="panel">
        <div className="section-heading"><h2>발행된 작업 <span className="section-count">{visibleWork.length}</span></h2>
          {session?.is_pm && <Button type="button" disabled={!visibleWork.some((row) => selectedWork.includes(keyFor(row)))} onClick={() => void acknowledgeSelected()}><Check aria-hidden="true" size={16} />선택한 작업 확인</Button>}
        </div>
        <div className="dashboard-filters"><label>프로젝트<select value={filter} onChange={(event) => setFilter(event.target.value)}><option value="">전체</option>
          {projects.map((project) => <option key={project.project_id} value={project.project_id}>{projectName(project)}</option>)}</select></label>
          <label>개발자<select aria-label="개발자 필터" value={developerFilter} onChange={(event) => setDeveloperFilter(event.target.value)}><option value="">전체</option>
            {people.map((developer) => <option key={developer.id} value={developer.id}>{developer.name}</option>)}
            {work.some((item) => !item.developer) && <option value="unrecorded">수행자 미기록</option>}</select></label>
          <label>Feature<select value={featureFilter} onChange={(event) => setFeatureFilter(event.target.value)}><option value="">전체</option>
            {records.filter((row) => row.kind === "feature").map((row) => <option key={`${row.project.project_id}:${row.id}`} value={row.id}>{String(row.content.name)}</option>)}</select></label>
          <label>완료 기간<select value={period} onChange={(event) => setPeriod(event.target.value)}><option value="">전체</option><option value="today">오늘</option><option value="week">이번 주</option><option value="month">이번 달</option></select></label>
          <label>PM 확인<select value={review} onChange={(event) => setReview(event.target.value)}><option value="">전체</option><option value="checked">확인 완료</option><option value="pending">미확인</option></select></label>
        </div>
        {visibleWork.map((entry) => <div key={keyFor(entry)} className="dashboard-item">
          {session?.is_pm && !entry.acknowledged && <input type="checkbox" aria-label={`${workTitle(entry)} 확인 선택`}
            checked={selectedWork.includes(keyFor(entry))} onChange={(event) => setSelectedWork((selected) => event.target.checked
              ? [...selected, keyFor(entry)] : selected.filter((key) => key !== keyFor(entry)))} />}
          <WorkDetails work={entry} preview />
        </div>)}
        {!visibleWork.length && <p>조건에 맞는 발행 기록이 없습니다.</p>}
      </section>}
      {view === "Projects" && <section className="panel">
        {!projects.length && <p>접근 가능한 프로젝트가 없습니다.</p>}
        {projects.filter((project) => !filter || project.project_id === filter).map((project) => <details className="work-details" key={project.project_id} open={filter === project.project_id || undefined}>
          <summary><strong>{projectName(project)}</strong><span>{formatDate(project.published_at)}</span></summary>
          <h3>Feature</h3><ul>{records.filter((row) => row.project.project_id === project.project_id && row.kind === "feature")
            .map((row) => <li key={row.id}><details className="work-details">
              <summary>{String(row.content.name)} · {String(row.content.status)}</summary>
              <ul>{((row.content.requirements ?? []) as { id: string; text: string }[])
                .map((requirement) => <li key={requirement.id}><strong>{requirement.id}</strong> {requirement.text}</li>)}</ul>
            </details></li>)}</ul>
          <h3>Work Items</h3>{work.filter((entry) => entry.project.project_id === project.project_id).map((entry) => <WorkDetails key={entry.id} work={entry} />)}
          {(["special_logic", "decision"] as const).map((kind) => {
            const items = records.filter((row) => row.project.project_id === project.project_id && row.kind === kind);
            return items.length > 0 && <div key={kind}><h3>{kind === "special_logic" ? "현재 특이 로직" : "공식 설계 판단"}</h3><ul>
              {items.map((row) => <li key={row.id}><strong>{String(row.content.key)}</strong> {String(row.content.text)}</li>)}
            </ul></div>;
          })}
        </details>)}
      </section>}
      {view === "Developers" && <section className="panel developer-list">
        {!people.length && <p>발행된 개발자 기록이 없습니다.</p>}
        <div className="person-buttons">{people.map((entry) => <button key={entry.id} aria-pressed={selected === entry.id} onClick={() => setSelected(entry.id)}><Avatar person={entry} />{entry.name}
          {entry.nickname && entry.nickname !== entry.originalName && <small>{entry.originalName}</small>}</button>)}</div>
        {person && <><h2>{person.name}</h2>
          <p>발행된 이름 {[...new Set(personWork.map((row) => row.developer?.originalName))].join(", ")}</p>
          {session?.is_pm && personWork[0] && <NicknameForm key={person.id} nickname={person.nickname}
            save={(nickname) => saveNickname(personWork[0].project.project_id, person, nickname)} />}
          <div className="dashboard-filters">
          <label>프로젝트<select value={filter} onChange={(event) => setFilter(event.target.value)}><option value="">전체</option>
            {projects.map((project) => <option key={project.project_id} value={project.project_id}>{projectName(project)}</option>)}</select></label>
          <label>완료 기간<select value={period} onChange={(event) => setPeriod(event.target.value)}><option value="">전체</option><option value="today">오늘</option><option value="week">이번 주</option><option value="month">이번 달</option></select></label>
        </div>{personWork.filter((row) => (!filter || row.project.project_id === filter) && (!period || completedSince(row, since)))
          .map((entry) => <WorkDetails key={keyFor(entry)} work={entry} />)}</>}
      </section>}
      {view === "Publications" && <div className="settings-grid">
        {!projects.length && <p>접근 가능한 프로젝트가 없습니다.</p>}
        {projects.map((project) => <PublicationList key={project.project_id} project={project.project_id}
          name={projectName(project)} pm={Boolean(session?.is_pm)} refresh={() => setRevision((current) => current + 1)} />)}
      </div>}
      {view === "Settings" && <Settings projects={projects} pm={Boolean(session?.is_pm)} appearance={session?.appearance ?? null}
        refresh={() => { setRevision((current) => current + 1); void api<Session>("/api/session").then(setSession).catch(() => {}); }} />}
      {view === "알림" && <Notifications />}
      {view === "Search" && <section className="panel">
        <div className="dashboard-filters">
          <label>프로젝트<select value={filter} onChange={(event) => setFilter(event.target.value)}><option value="">전체</option>
            {projects.map((project) => <option key={project.project_id} value={project.project_id}>{projectName(project)}</option>)}</select></label>
          <label>개발 지식<select value={knowledgeFilter} onChange={(event) => setKnowledgeFilter(event.target.value)}><option value="">전체</option>
            <option value="current">현재 정보</option><option value="work_item">Work Item 이력</option><option value="feature">Feature</option>
            <option value="decision">설계 결정</option><option value="special_logic">특이 로직</option><option value="collaboration">협업</option></select></label>
        </div>
        {!matched.length && <p>일치하는 기록이 없습니다.</p>}
        {matched.filter((row) => (!filter || row.project.project_id === filter) && (!knowledgeFilter ||
          (knowledgeFilter === "current" ? row.kind !== "work_item" : row.kind === knowledgeFilter))).map((row) => row.kind === "work_item"
          ? <WorkDetails key={row.id} work={workRow(row)} />
          : row.kind === "collaboration" && row.content.target_kind === "work_item" ? <details key={row.id} className="work-details">
            <summary>{String(row.content.body)}</summary><Collaboration project={row.project.project_id} work={String(row.content.target_id)} />
          </details>
          : <p key={row.id}><button onClick={() => { setFilter(row.project.project_id); setView("Projects"); }}>
            {String(row.content.name ?? row.content.text ?? projectName(row.project))}</button></p>)}
      </section>}
    </main>
  </div>;
}

createRoot(document.getElementById("app")!).render(<App />);
