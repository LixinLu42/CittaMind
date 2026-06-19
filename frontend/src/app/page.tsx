"use client";

import { useEffect, useState } from "react";
import {
  CheckCircle2,
  Globe2,
  Layers3,
  ListTodo,
  MessageSquare,
  RefreshCcw,
  Route,
  Shapes,
  X
} from "lucide-react";
import { ChatPanel } from "../components/ChatPanel";
import { api, type Capability, type Task, type ToolTrace } from "../lib/api";
import { dictionaries, type AppCopy, type Locale } from "../lib/i18n";

type DetailPanel = "tasks" | "traces" | null;

const taskStatusKey = (status: string): keyof AppCopy["tasks"] => {
  if (status === "completed" || status === "running" || status === "queued" || status === "failed") {
    return status;
  }
  return "completed";
};

const traceLabel = (tool: string, copy: AppCopy) => {
  const keys = Object.keys(copy.capabilities.names) as Array<keyof AppCopy["capabilities"]["names"]>;
  const capability = keys.find((key) => tool.includes(key));
  return capability ? copy.capabilities.names[capability] : copy.traces.step;
};

export default function Home() {
  const [locale, setLocale] = useState<Locale>("zh");
  const [capabilities, setCapabilities] = useState<Capability[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [traces, setTraces] = useState<ToolTrace[]>([]);
  const [status, setStatus] = useState<"connecting" | "online" | "unavailable">("connecting");
  const [detailPanel, setDetailPanel] = useState<DetailPanel>(null);
  const [toolsOpen, setToolsOpen] = useState(false);
  const t = dictionaries[locale];

  const refreshTasks = async () => {
    const response = await api.tasks();
    setTasks(response.tasks);
  };

  useEffect(() => {
    let mounted = true;
    Promise.all([api.health(), api.capabilities(), api.tasks()])
      .then(([, capabilityResponse, taskResponse]) => {
        if (!mounted) return;
        setCapabilities(capabilityResponse.capabilities);
        setTasks(taskResponse.tasks);
        setStatus("online");
      })
      .catch(() => {
        if (!mounted) return;
        setStatus("unavailable");
      });
    return () => {
      mounted = false;
    };
  }, []);

  const closeDetails = () => setDetailPanel(null);

  return (
    <main className="app-shell">
      <header className="app-header">
        <div className="brand">
          <span className="brand-symbol">
            <Layers3 aria-hidden="true" size={19} />
          </span>
          <strong>CittaMind</strong>
        </div>

        <nav className="top-nav" aria-label="CittaMind navigation">
          <button
            className={!detailPanel && !toolsOpen ? "active" : ""}
            type="button"
            onClick={() => {
              closeDetails();
              setToolsOpen(false);
            }}
          >
            <MessageSquare aria-hidden="true" size={16} />
            {t.nav.workspace}
          </button>
          <button
            className={detailPanel === "tasks" ? "active" : ""}
            type="button"
            onClick={() => {
              setToolsOpen(false);
              setDetailPanel("tasks");
              void refreshTasks();
            }}
          >
            <ListTodo aria-hidden="true" size={16} />
            {t.nav.tasks}
          </button>
          <button
            className={toolsOpen ? "active" : ""}
            type="button"
            onClick={() => {
              closeDetails();
              setToolsOpen(true);
            }}
          >
            <Shapes aria-hidden="true" size={16} />
            {t.nav.capabilities}
          </button>
          <button
            className={detailPanel === "traces" ? "active" : ""}
            type="button"
            onClick={() => {
              setToolsOpen(false);
              setDetailPanel("traces");
            }}
          >
            <Route aria-hidden="true" size={16} />
            {t.nav.traces}
          </button>
        </nav>

        <div className="header-controls">
          <span className={`connection-status ${status}`}>
            <CheckCircle2 aria-hidden="true" size={14} />
            {t.status[status]}
          </span>
          <div className="language-control" aria-label={t.languageLabel}>
            <Globe2 aria-hidden="true" size={15} />
            <button className={locale === "zh" ? "active" : ""} type="button" onClick={() => setLocale("zh")}>
              {t.languageChinese}
            </button>
            <button className={locale === "en" ? "active" : ""} type="button" onClick={() => setLocale("en")}>
              {t.languageEnglish}
            </button>
          </div>
        </div>
      </header>

      <ChatPanel
        copy={t}
        capabilities={capabilities}
        toolsOpen={toolsOpen}
        onToolsOpenChange={setToolsOpen}
        onTraces={(nextTraces) => {
          setTraces(nextTraces);
          void refreshTasks().catch(() => undefined);
        }}
      />

      {detailPanel ? (
        <div className="drawer-layer" role="presentation" onMouseDown={closeDetails}>
          <aside
            className="detail-drawer"
            role="dialog"
            aria-modal="true"
            aria-label={detailPanel === "tasks" ? t.tasks.title : t.traces.title}
            onMouseDown={(event) => event.stopPropagation()}
          >
            <div className="drawer-header">
              <div>
                <span className="drawer-kicker">CittaMind</span>
                <h2>{detailPanel === "tasks" ? t.tasks.title : t.traces.title}</h2>
              </div>
              <div className="drawer-actions">
                {detailPanel === "tasks" ? (
                  <button
                    className="icon-button quiet"
                    type="button"
                    onClick={() => void refreshTasks()}
                    title={t.tasks.refresh}
                    aria-label={t.tasks.refresh}
                  >
                    <RefreshCcw aria-hidden="true" size={17} />
                  </button>
                ) : null}
                <button
                  className="icon-button quiet"
                  type="button"
                  onClick={closeDetails}
                  title={t.common.close}
                  aria-label={t.common.close}
                >
                  <X aria-hidden="true" size={18} />
                </button>
              </div>
            </div>

            <div className="drawer-content">
              {detailPanel === "tasks" ? (
                tasks.length === 0 ? (
                  <div className="drawer-empty">{t.tasks.empty}</div>
                ) : (
                  <ul className="compact-list">
                    {tasks.map((task) => (
                      <li key={task.id}>
                        <div className="list-meta">
                          <span className={`status-dot ${task.status}`} />
                          <span>{t.tasks[taskStatusKey(task.status)]}</span>
                          <time>{new Date(task.created_at).toLocaleString(locale === "zh" ? "zh-CN" : "en-US")}</time>
                        </div>
                        <strong>{task.title}</strong>
                        <p>{task.summary}</p>
                      </li>
                    ))}
                  </ul>
                )
              ) : traces.length === 0 ? (
                <div className="drawer-empty">{t.traces.empty}</div>
              ) : (
                <ul className="compact-list trace-list">
                  {traces.map((trace) => (
                    <li key={trace.id}>
                      <div className="list-meta">
                        <span className={`status-dot ${trace.status}`} />
                        <span>{traceLabel(trace.tool, t)}</span>
                        <time>{trace.duration_ms} ms</time>
                      </div>
                      <strong>{traceLabel(trace.tool, t)}</strong>
                      <p>{t.traces.completed}</p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </aside>
        </div>
      ) : null}
    </main>
  );
}
