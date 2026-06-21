import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Briefcase,
  Check,
  ChevronRight,
  Code2,
  Github,
  LayoutDashboard,
  LogOut,
  Plus,
  Search,
  Sparkles,
  User,
  Users,
  X,
} from "lucide-react";
import "./styles.css";

const API = (import.meta.env.VITE_API_URL || "/api").replace(/\/$/, "");
const SKILL_OPTIONS = ["Python", "SQL", "React", "Flask", "FastAPI", "JavaScript", "ML", "Java", "C++", "UI/UX", "Git", "MySQL"];
const INTEREST_OPTIONS = ["AI", "Web Development", "Open Source", "Hackathon", "Backend", "Frontend", "Data Science"];
const AVAILABILITY_OPTIONS = ["Weekdays", "Weekends", "Flexible", "Unavailable"];
const EXPERIENCE_OPTIONS = ["Beginner", "Intermediate", "Advanced"];
const blankProfile = {
  name: "",
  email: "",
  skills: [],
  tech_stack: "",
  interests: [],
  experience_level: "Beginner",
  availability: "Flexible",
  github_link: "",
  linkedin_link: "",
};
const blankProject = {
  title: "",
  description: "",
  domain: "",
  required_roles: "",
  required_skills: "",
  duration: "",
  difficulty: "Beginner",
  status: "Recruiting",
  deadline: "",
  project_type: "",
  location_mode: "Remote",
  github_link: "",
  demo_link: "",
  meeting_link: "",
  notes: "",
};

function App() {
  const [user, setUser] = useState(null);
  const [view, setView] = useState("dashboard");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/auth/me").then((data) => setUser(data.user)).catch((err) => setError(err.message)).finally(() => setLoading(false));
    function handleUnauthorized() {
      setUser(null);
      setView("dashboard");
    }
    window.addEventListener("buildforge:unauthorized", handleUnauthorized);
    return () => window.removeEventListener("buildforge:unauthorized", handleUnauthorized);
  }, []);

  if (loading) return <div className="boot">BuildForge</div>;
  if (error) return <div className="boot error-boot">{error}</div>;
  if (!user) return <AuthScreen onAuth={setUser} />;

  return (
    <div className="app-shell">
      <Sidebar view={view} setView={setView} user={user} onLogout={() => logout(setUser)} />
      <main className="main">
        <Topbar user={user} />
        {view === "dashboard" && <Dashboard setView={setView} />}
        {view === "projects" && <Marketplace />}
        {view === "profile" && <Profile user={user} setUser={setUser} />}
        {view === "portfolio" && <Portfolio />}
      </main>
    </div>
  );
}

function AuthScreen({ onAuth }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setError("");
    try {
      const data = await api(`/auth/${mode}`, {
        method: "POST",
        body: JSON.stringify(form),
      });
      onAuth(data.user);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="auth-layout">
      <section className="auth-panel">
        <div className="brand-row">
          <div className="brand-mark"><Code2 size={24} /></div>
          <span>BuildForge</span>
        </div>
        <h1>Find sharp teammates and useful open-source work.</h1>
        <p>BuildForge matches students to projects, collaborators, and starter issues using skills, interests, and availability.</p>
      </section>
      <form className="auth-card" onSubmit={submit}>
        <div>
          <p className="eyebrow">{mode === "login" ? "Welcome back" : "Create account"}</p>
          <h2>{mode === "login" ? "Log in" : "Sign up"}</h2>
        </div>
        {mode === "signup" && (
          <input placeholder="Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
        )}
        <input placeholder="Email" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <input placeholder="Password" type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        {error && <p className="error">{error}</p>}
        <button className="primary" type="submit">
          {mode === "login" ? "Log in" : "Create account"} <ChevronRight size={18} />
        </button>
        <button className="link-button" type="button" onClick={() => setMode(mode === "login" ? "signup" : "login")}>
          {mode === "login" ? "Need an account? Sign up" : "Already have an account? Log in"}
        </button>
      </form>
    </div>
  );
}

function Sidebar({ view, setView, user, onLogout }) {
  const items = [
    ["dashboard", LayoutDashboard, "Dashboard"],
    ["projects", Briefcase, "Marketplace"],
    ["profile", User, "Profile"],
    ["portfolio", Github, "Portfolio"],
  ];
  return (
    <aside className="sidebar">
      <div className="brand-row">
        <div className="brand-mark"><Code2 size={22} /></div>
        <span>BuildForge</span>
      </div>
      <nav>
        {items.map(([key, Icon, label]) => (
          <button key={key} className={view === key ? "active" : ""} onClick={() => setView(key)}>
            <Icon size={18} /> {label}
          </button>
        ))}
      </nav>
      <div className="sidebar-user">
        <strong>{user.name}</strong>
        <small>{user.email}</small>
        <button onClick={onLogout}><LogOut size={16} /> Logout</button>
      </div>
    </aside>
  );
}

function Topbar({ user }) {
  return (
    <header className="topbar">
      <div>
        <p className="eyebrow">Student builder network</p>
        <h1>Good projects need the right people.</h1>
      </div>
      <div className="topbar-pill"><Sparkles size={16} /> {user.name}</div>
    </header>
  );
}

function Dashboard({ setView }) {
  const [data, setData] = useState(null);
  const [selectedProject, setSelectedProject] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    loadDashboard();
  }, []);

  async function loadDashboard() {
    setError("");
    try {
      setData(await api("/dashboard"));
    } catch (err) {
      setError(err.message);
    }
  }

  if (!data && error) return <ErrorBanner message={error} onRetry={loadDashboard} />;
  if (!data) return <SectionLoader />;

  return (
    <div className="stack">
      {error && <ErrorBanner message={error} onRetry={loadDashboard} />}
      <div className="metric-grid">
        <Metric label="Recommended projects" value={data.recommended_projects.length} icon={Briefcase} />
        <Metric label="Teammate matches" value={data.recommended_teammates.length} icon={Users} />
        <Metric label="Open-source leads" value={data.recommended_opportunities.length} icon={Github} />
      </div>

      <section className="section-header">
        <h2>Recommended projects</h2>
        <button className="ghost" onClick={() => setView("projects")}>Browse all</button>
      </section>
      <div className="card-grid">
        {data.recommended_projects.length ? data.recommended_projects.map((project) => (
          <ProjectCard key={project.id} project={project} compact onOpen={setSelectedProject} />
        )) : <EmptyState title="No project recommendations yet" text="Run the seed script or update your profile skills to see real project matches." />}
      </div>

      <section className="split-grid">
        <Panel title="Teammates for your projects">
          {data.recommended_teammates.length ? data.recommended_teammates.map((item, index) => (
            <div className="row-card" key={`${item.user.id}-${index}`}>
              <div>
                <strong>{item.user.name}</strong>
                <small>{item.project_title} match score {item.score}</small>
              </div>
              <span className="badge green">Match</span>
            </div>
          )) : <Empty text="Create a project to see teammate matches." />}
        </Panel>
        <Panel title="Open-source opportunities">
          {data.recommended_opportunities.length ? data.recommended_opportunities.map((item) => (
            <div className="row-card" key={item.id}>
              <div>
                <strong>{item.repository_name}</strong>
                <small>{item.issue_title} · {item.why_it_matches} · {item.match_score}% match</small>
              </div>
              <button className="secondary mini" onClick={() => api(`/opportunities/${item.id}/save`, { method: "POST" })}>
                {item.good_first_issue ? "Save good-first issue" : "Save"}
              </button>
            </div>
          )) : <Empty text="Run the seed script to load open-source opportunities." />}
        </Panel>
      </section>

      <section className="split-grid">
        <Panel title="Your applications">
          {data.applications.length ? data.applications.map((item) => (
            <div className="row-card" key={item.id}>
              <div>
                <strong>{item.project.title}</strong>
                <small>{item.project.owner_name}</small>
              </div>
              <StatusWithHelp status={item.status} />
            </div>
          )) : <Empty text="No applications yet." />}
        </Panel>
        <Panel title="Created projects">
          {data.created_projects.length ? data.created_projects.map((project) => (
            <OwnerProject key={project.id} project={project} />
          )) : <Empty text="No created projects yet." />}
        </Panel>
      </section>

      <Panel title="Next actions">
        <div className="action-grid">
          <button className="row-card" onClick={() => setView("profile")}>
            <div><strong>Complete profile</strong><small>Add skills and interests for better matches.</small></div>
            <ChevronRight size={18} />
          </button>
          <button className="row-card" onClick={() => setView("projects")}>
            <div><strong>Create a project</strong><small>Publish a project and review applicants.</small></div>
            <ChevronRight size={18} />
          </button>
          <button className="row-card" onClick={() => setView("projects")}>
            <div><strong>Apply to projects</strong><small>Open a project card and submit an application.</small></div>
            <ChevronRight size={18} />
          </button>
          <div className="row-card owner-heading">
            <div><strong>Review applicants</strong><small>Use Created projects when people apply.</small></div>
            <span className="badge blue">Dashboard</span>
          </div>
        </div>
      </Panel>
      {selectedProject && <ProjectDetailsModal projectId={selectedProject.id} onClose={() => setSelectedProject(null)} onApplied={loadDashboard} />}
    </div>
  );
}

function Marketplace() {
  const [projects, setProjects] = useState([]);
  const [selectedProject, setSelectedProject] = useState(null);
  const [filters, setFilters] = useState({ search: "", domain: "", skill: "", difficulty: "", duration: "" });
  const [form, setForm] = useState(blankProject);
  const [refresh, setRefresh] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [publishing, setPublishing] = useState(false);

  const query = useMemo(() => new URLSearchParams(Object.entries(filters).filter(([, value]) => value)).toString(), [filters]);

  useEffect(() => {
    loadProjects();
  }, [query, refresh]);

  async function loadProjects() {
    setLoading(true);
    setError("");
    try {
      setProjects(await api(`/projects${query ? `?${query}` : ""}`));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function createProject(event) {
    event.preventDefault();
    setFormError("");
    setPublishing(true);
    try {
      await api("/projects", { method: "POST", body: JSON.stringify(form) });
      setForm(blankProject);
      setRefresh((value) => value + 1);
    } catch (err) {
      setFormError(err.message);
    } finally {
      setPublishing(false);
    }
  }

  return (
    <div className="marketplace">
      {error && <ErrorBanner message={error} onRetry={loadProjects} />}
      <section className="project-tools">
        <div className="searchbar">
          <Search size={18} />
          <input placeholder="Search projects" value={filters.search} onChange={(e) => setFilters({ ...filters, search: e.target.value })} />
        </div>
        <input placeholder="Domain" value={filters.domain} onChange={(e) => setFilters({ ...filters, domain: e.target.value })} />
        <input placeholder="Skill" value={filters.skill} onChange={(e) => setFilters({ ...filters, skill: e.target.value })} />
        <select value={filters.difficulty} onChange={(e) => setFilters({ ...filters, difficulty: e.target.value })}>
          <option value="">Any difficulty</option>
          <option>Beginner</option>
          <option>Intermediate</option>
          <option>Advanced</option>
        </select>
        <input placeholder="Duration" value={filters.duration} onChange={(e) => setFilters({ ...filters, duration: e.target.value })} />
      </section>

      <section className="split-grid wide-left">
        <div className="card-grid">
          {loading ? <SectionLoader /> : projects.length ? projects.map((project) => (
            <ProjectCard key={project.id} project={project} onOpen={setSelectedProject} />
          )) : <EmptyState title="No projects found" text="Clear filters or run python seed.py to load real MySQL project data." />}
        </div>
        <form className="panel form-panel" onSubmit={createProject}>
          <h2>Create project</h2>
          <input placeholder="Title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          <textarea placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <input placeholder="Domain" value={form.domain} onChange={(e) => setForm({ ...form, domain: e.target.value })} />
          <input placeholder="Required roles" value={form.required_roles} onChange={(e) => setForm({ ...form, required_roles: e.target.value })} />
          <input placeholder="Required skills, comma-separated" value={form.required_skills} onChange={(e) => setForm({ ...form, required_skills: e.target.value })} />
          <input placeholder="Duration" value={form.duration} onChange={(e) => setForm({ ...form, duration: e.target.value })} />
          <input placeholder="Deadline" value={form.deadline} onChange={(e) => setForm({ ...form, deadline: e.target.value })} />
          <input placeholder="Project type" value={form.project_type} onChange={(e) => setForm({ ...form, project_type: e.target.value })} />
          <input placeholder="GitHub repo link" value={form.github_link} onChange={(e) => setForm({ ...form, github_link: e.target.value })} />
          <input placeholder="Demo link" value={form.demo_link} onChange={(e) => setForm({ ...form, demo_link: e.target.value })} />
          <input placeholder="Meeting link" value={form.meeting_link} onChange={(e) => setForm({ ...form, meeting_link: e.target.value })} />
          <textarea placeholder="Workspace notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          <select value={form.location_mode} onChange={(e) => setForm({ ...form, location_mode: e.target.value })}>
            <option>Remote</option>
            <option>Hybrid</option>
            <option>In-person</option>
          </select>
          <select value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })}>
            <option>Beginner</option>
            <option>Intermediate</option>
            <option>Advanced</option>
          </select>
          <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
            <option>Recruiting</option>
            <option>Ongoing</option>
            <option>Completed</option>
          </select>
          {formError && <p className="error">{formError}</p>}
          <button className="primary" disabled={publishing}><Plus size={18} /> {publishing ? "Publishing..." : "Publish project"}</button>
        </form>
      </section>
      {selectedProject && <ProjectDetailsModal projectId={selectedProject.id} onClose={() => setSelectedProject(null)} onApplied={() => setRefresh((value) => value + 1)} />}
    </div>
  );
}

function Profile({ user, setUser }) {
  const [profile, setProfile] = useState(blankProfile);
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/profile")
      .then((data) => setProfile(normalizeProfile(data)))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  async function save(event) {
    event.preventDefault();
    setError("");
    setSaving(true);
    const payload = {
      ...profile,
      skills: listToCsv(profile.skills),
      tech_stack: listToCsv(profile.tech_stack),
      interests: listToCsv(profile.interests),
    };
    try {
      const updated = await api("/profile", { method: "PUT", body: JSON.stringify(payload) });
      setProfile(normalizeProfile(updated));
      setUser({ ...user, name: updated.name, email: updated.email, profile: updated });
      setSaved(true);
      setTimeout(() => setSaved(false), 1800);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <SectionLoader />;

  return (
    <form className="profile-grid" onSubmit={save}>
      <section className="panel">
        <h2>Builder profile</h2>
        {error && <p className="error">{error}</p>}
        <div className="two-col">
          <input placeholder="Name" value={profile.name} onChange={(e) => setProfile({ ...profile, name: e.target.value })} />
          <input placeholder="Email" value={profile.email} onChange={(e) => setProfile({ ...profile, email: e.target.value })} />
          <select value={profile.experience_level} onChange={(e) => setProfile({ ...profile, experience_level: e.target.value })}>
            {EXPERIENCE_OPTIONS.map((option) => <option key={option}>{option}</option>)}
          </select>
          <select value={profile.availability} onChange={(e) => setProfile({ ...profile, availability: e.target.value })}>
            {AVAILABILITY_OPTIONS.map((option) => <option key={option}>{option}</option>)}
          </select>
          <input placeholder="GitHub link" value={profile.github_link} onChange={(e) => setProfile({ ...profile, github_link: e.target.value })} />
          <input placeholder="LinkedIn link" value={profile.linkedin_link} onChange={(e) => setProfile({ ...profile, linkedin_link: e.target.value })} />
        </div>
        <ChipSelect label="Skills" options={SKILL_OPTIONS} selected={toList(profile.skills)} onChange={(skills) => setProfile({ ...profile, skills })} />
        <ChipSelect label="Tech stack" options={SKILL_OPTIONS} selected={toList(profile.tech_stack)} onChange={(tech_stack) => setProfile({ ...profile, tech_stack })} />
        <ChipSelect label="Interests" options={INTEREST_OPTIONS} selected={toList(profile.interests)} onChange={(interests) => setProfile({ ...profile, interests })} />
        <button className="primary" disabled={saving}><Check size={18} /> {saving ? "Saving..." : "Save profile"}</button>
        {saved && <p className="success">Profile saved.</p>}
      </section>
    </form>
  );
}

function Portfolio() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/portfolio").then(setData).catch((err) => setError(err.message));
  }, []);

  if (error) return <ErrorBanner message={error} />;
  if (!data) return <SectionLoader />;

  return (
    <div className="stack">
      <Panel title="Portfolio summary">
        <p className="modal-description">{data.summary}</p>
        <div className="tag-row">{data.skills_used.map((skill) => <span key={skill}>{skill}</span>)}</div>
      </Panel>
      <section className="split-grid">
        <Panel title="Accepted projects">
          {data.accepted_projects.length ? data.accepted_projects.map((project) => (
            <div className="row-card" key={project.id}><div><strong>{project.title}</strong><small>{project.domain} · {project.progress}% complete</small></div></div>
          )) : <Empty text="No accepted projects yet." />}
        </Panel>
        <Panel title="Completed projects">
          {data.completed_projects.length ? data.completed_projects.map((project) => (
            <div className="row-card" key={project.id}><div><strong>{project.title}</strong><small>{project.domain}</small></div></div>
          )) : <Empty text="No completed projects yet." />}
        </Panel>
      </section>
      <Panel title="Saved open-source opportunities">
        <p className="empty">{data.saved_opportunities.length} saved opportunities.</p>
      </Panel>
    </div>
  );
}

function ProjectCard({ project, compact, onOpen }) {
  const actionLabel = getProjectActionLabel(project);

  function openCard() {
    onOpen?.(project);
  }

  function handleKeyDown(event) {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      openCard();
    }
  }

  return (
    <article className="project-card clickable" tabIndex="0" role="button" onClick={openCard} onKeyDown={handleKeyDown}>
      <div className="card-title">
        <div>
          <h3>{project.title}</h3>
          <small>{project.owner_name} · {project.domain}</small>
        </div>
        <StatusBadge status={project.status} />
      </div>
      <p>{project.description}</p>
      <div className="tag-row">
        {(project.required_skills || []).map((skill) => <span key={skill}>{skill}</span>)}
      </div>
      <div className="meta-row">
        <span>{project.difficulty}</span>
        <span>{project.duration}</span>
        {project.deadline && <span>Due {project.deadline}</span>}
        {project.project_type && <span>{project.project_type}</span>}
        {project.location_mode && <span>{project.location_mode}</span>}
        {project.match_score !== undefined && <span>{project.match_score}% match</span>}
      </div>
      {!compact && (
        <button className="secondary" onClick={(event) => { event.stopPropagation(); openCard(); }}>
          {actionLabel}
        </button>
      )}
    </article>
  );
}

function ProjectDetailsModal({ projectId, onClose, onApplied }) {
  const [project, setProject] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [application, setApplication] = useState({ role_applied_for: "", message: "", relevant_link: "" });

  useEffect(() => {
    api(`/projects/${projectId}`).then(setProject).catch((err) => setError(err.message));
  }, [projectId]);

  async function apply() {
    setBusy(true);
    setError("");
    try {
      await api(`/projects/${project.id}/apply`, { method: "POST", body: JSON.stringify(application) });
      const updated = await api(`/projects/${project.id}`);
      setProject(updated);
      onApplied?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (!project && !error) {
    return (
      <div className="modal-backdrop" onClick={onClose}>
        <section className="modal-card" onClick={(event) => event.stopPropagation()}>
          <SectionLoader />
        </section>
      </div>
    );
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <section className="modal-card" onClick={(event) => event.stopPropagation()}>
        <button className="modal-close" onClick={onClose} title="Close"><X size={18} /></button>
        {error && !project ? (
          <p className="error">{error}</p>
        ) : (
          <>
            <div className="card-title">
              <div>
                <p className="eyebrow">{project.domain}</p>
                <h2>{project.title}</h2>
                <small>{project.owner_name} · {project.duration} · {project.difficulty}</small>
              </div>
              <StatusBadge status={project.status} />
            </div>
            <p className="modal-description">{project.description}</p>
            <div className="detail-block">
              <strong>Required roles</strong>
              <p>{project.required_roles}</p>
            </div>
            <div className="detail-block">
              <strong>Required skills</strong>
              <div className="tag-row">
                {(project.required_skills || []).map((skill) => <span key={skill}>{skill}</span>)}
              </div>
            </div>
            <div className="meta-row">
              {project.deadline && <span>Deadline {project.deadline}</span>}
              {project.project_type && <span>{project.project_type}</span>}
              {project.location_mode && <span>{project.location_mode}</span>}
              {project.match_score !== undefined && <span>{project.match_score}% match</span>}
            </div>
            <div className="workspace-grid">
              <Panel title="Project workspace">
                <div className="workspace-line"><strong>Progress</strong><span>{project.progress}%</span></div>
                <div className="progress-track"><div style={{ width: `${project.progress}%` }} /></div>
                <div className="workspace-line"><strong>GitHub</strong><a href={project.github_link || "#"} target="_blank">{project.github_link || "Not added"}</a></div>
                <div className="workspace-line"><strong>Demo</strong><a href={project.demo_link || "#"} target="_blank">{project.demo_link || "Not added"}</a></div>
                <div className="workspace-line"><strong>Meeting</strong><a href={project.meeting_link || "#"} target="_blank">{project.meeting_link || "Not added"}</a></div>
                <p className="modal-description">{project.notes || "No notes yet."}</p>
              </Panel>
              <Panel title="Team members">
                {project.members?.length ? project.members.map((member) => (
                  <div className="row-card" key={member.id}><div><strong>{member.name}</strong><small>{member.role} · {member.email}</small></div></div>
                )) : <Empty text="No accepted members yet." />}
              </Panel>
            </div>
            <Panel title="Task board">
              <div className="task-board">
                {["To Do", "In Progress", "Done"].map((column) => (
                  <div className="task-column" key={column}>
                    <strong>{column}</strong>
                    {(project.tasks || []).filter((task) => task.status === column).map((task) => <span key={task.id}>{task.title}</span>)}
                  </div>
                ))}
              </div>
            </Panel>
            {!project.application_status && project.owner_id !== project.viewer_id && project.status === "Recruiting" && (
              <div className="apply-fields">
                <input placeholder="Role applied for" value={application.role_applied_for} onChange={(e) => setApplication({ ...application, role_applied_for: e.target.value })} />
                <textarea placeholder="Message to project owner" value={application.message} onChange={(e) => setApplication({ ...application, message: e.target.value })} />
                <input placeholder="Relevant link" value={application.relevant_link} onChange={(e) => setApplication({ ...application, relevant_link: e.target.value })} />
              </div>
            )}
            {error && <p className="error">{error}</p>}
            <button className="primary modal-action" disabled={busy || project.owner_id === project.viewer_id || project.application_status || project.status !== "Recruiting"} onClick={apply}>
              {busy ? "Applying..." : getProjectActionLabel(project)}
            </button>
            {project.application_status === "Pending" && <p className="status-note">Waiting for project owner approval.</p>}
          </>
        )}
      </section>
    </div>
  );
}

function getProjectActionLabel(project) {
  if (project.owner_id === project.viewer_id) return "Your project";
  if (project.application_status) return project.application_status;
  if (project.status !== "Recruiting") return project.status;
  return "Apply to join";
}

function OwnerProject({ project }) {
  const [applicants, setApplicants] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadApplicants();
  }, [project.id]);

  async function loadApplicants() {
    setLoading(true);
    try {
      setApplicants(await api(`/projects/${project.id}/applicants`));
    } catch (err) {
      setApplicants([]);
      console.error(err);
    } finally {
      setLoading(false);
    }
  }

  async function updateStatus(id, status) {
    const updated = await api(`/applications/${id}`, { method: "PUT", body: JSON.stringify({ status }) });
    setApplicants((items) => items.map((item) => (item.id === id ? updated : item)));
  }

  return (
    <div className="owner-project">
      <div className="row-card owner-heading">
        <div>
          <strong>{project.title}</strong>
          <small>{project.domain} · {project.status} · {applicants.length} applicants</small>
        </div>
        <span className="badge blue">Review applicants</span>
      </div>
      <div className="applicant-list">
        {loading ? <Empty text="Loading applicants..." /> : applicants.length ? applicants.map((item) => (
          <div className="applicant" key={item.id}>
            <div>
              <strong>{item.applicant.name}</strong>
              <small>{item.applicant.email}</small>
              <small>{(item.applicant_profile?.skills || []).join(", ") || "No skills added"}</small>
              <small>{item.role_applied_for || "Role not specified"} · {item.message || "No message"}</small>
              {item.relevant_link && <a href={item.relevant_link} target="_blank">Relevant link</a>}
            </div>
            <StatusBadge status={item.status} />
            <button className="icon accept" title="Accept" onClick={() => updateStatus(item.id, "Accepted")}><Check size={16} /></button>
            <button className="icon reject" title="Reject" onClick={() => updateStatus(item.id, "Rejected")}><X size={16} /></button>
          </div>
        )) : <Empty text="No applicants yet." />}
      </div>
    </div>
  );
}

function Metric({ label, value, icon: Icon }) {
  return (
    <div className="metric">
      <Icon size={22} />
      <div><strong>{value}</strong><span>{label}</span></div>
    </div>
  );
}

function Panel({ title, children }) {
  return <section className="panel"><h2>{title}</h2><div className="panel-stack">{children}</div></section>;
}

function ChipSelect({ label, options, selected, onChange }) {
  function toggle(option) {
    onChange(selected.includes(option) ? selected.filter((item) => item !== option) : [...selected, option]);
  }

  return (
    <div className="chip-field">
      <label>{label}</label>
      <div className="chip-box">
        {options.map((option) => (
          <button className={selected.includes(option) ? "chip selected" : "chip"} type="button" key={option} onClick={() => toggle(option)}>
            {option}
          </button>
        ))}
      </div>
    </div>
  );
}

function StatusBadge({ status }) {
  const kind = String(status || "").toLowerCase();
  return <span className={`badge ${kind}`}>{status}</span>;
}

function StatusWithHelp({ status }) {
  return (
    <div className="status-stack">
      <StatusBadge status={status} />
      {status === "Pending" && <small title="Waiting for project owner approval.">Waiting for project owner approval.</small>}
    </div>
  );
}

function Empty({ text }) {
  return <p className="empty">{text}</p>;
}

function EmptyState({ title, text }) {
  return (
    <div className="empty-state">
      <h3>{title}</h3>
      <p>{text}</p>
    </div>
  );
}

function ErrorBanner({ message, onRetry }) {
  return (
    <div className="error-banner">
      <span>{message}</span>
      {onRetry && <button type="button" onClick={onRetry}>Retry</button>}
    </div>
  );
}

function SectionLoader() {
  return <div className="panel">Loading workspace...</div>;
}

async function api(path, options = {}) {
  const { headers, ...rest } = options;
  try {
    const response = await fetch(`${API}${path}`, {
      credentials: "include",
      headers: { "Content-Type": "application/json", ...(headers || {}) },
      ...rest,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      if (response.status === 401) {
        window.dispatchEvent(new Event("buildforge:unauthorized"));
      }
      throw new Error(data.error || `Request failed with status ${response.status}`);
    }
    return data;
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(`Cannot reach the BuildForge API at ${API}. Check that Flask is running and CORS allows this frontend URL.`);
    }
    throw error;
  }
}

function toList(value) {
  if (Array.isArray(value)) return value;
  if (!value) return [];
  return String(value).split(",").map((item) => item.trim()).filter(Boolean);
}

function listToCsv(value) {
  return toList(value).join(",");
}

function normalizeProfile(data) {
  return {
    ...blankProfile,
    ...data,
    skills: toList(data.skills),
    tech_stack: toList(data.tech_stack),
    interests: toList(data.interests),
    availability: data.availability || "Flexible",
    experience_level: data.experience_level || "Beginner",
  };
}

async function logout(setUser) {
  await api("/auth/logout", { method: "POST" });
  setUser(null);
}

createRoot(document.getElementById("root")).render(<App />);
