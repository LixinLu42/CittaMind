"use client";

import { useEffect, useMemo, useState } from "react";
import { Activity, Boxes, BrainCircuit, CheckCircle2, Globe2, Layers3, ListChecks, ShieldCheck } from "lucide-react";
import { ChatPanel } from "../components/ChatPanel";
import { TaskPanel } from "../components/TaskPanel";
import { ToolTracePanel } from "../components/ToolTracePanel";
import { CapabilityGrid } from "../components/CapabilityGrid";
import { api, type Capability, type HealthResponse, type Task, type ToolTrace } from "../lib/api";
import { dictionaries, type Locale } from "../lib/i18n";

export default function Home() {
  const [locale, setLocale] = useState<Locale>("zh");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [capabilities, setCapabilities] = useState<Capability[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [traces, setTraces] = useState<ToolTrace[]>([]);
  const [status, setStatus] = useState<"connecting" | "online" | "unavailable">("connecting");
  const t = dictionaries[locale];

  const refreshTasks = async () => {
    const response = await api.tasks();
    setTasks(response.tasks);
  };

  useEffect(() => {
    let mounted = true;
    Promise.all([api.health(), api.capabilities(), api.tasks()])
      .then(([healthResponse, capabilityResponse, taskResponse]) => {
        if (!mounted) return;
        setHealth(healthResponse);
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

  const metrics = useMemo(
    () => [
      { label: t.metrics.api, value: t.status[status], icon: Activity },
      {
        label: t.metrics.engine,
        value: health?.engine_mode === "production_ready" ? t.status.realReady : t.status.sandbox,
        icon: BrainCircuit
      },
      { label: t.metrics.capabilities, value: String(capabilities.length), icon: Boxes },
      { label: t.metrics.tasks, value: String(tasks.length), icon: ListChecks }
    ],
    [capabilities.length, health?.engine_mode, status, tasks.length, t]
  );

  return (
    <main className="app-frame">
      <aside className="sidebar" aria-label="CittaMind navigation">
        <div className="brand-block">
          <div className="brand-mark">
            <Layers3 aria-hidden="true" size={20} />
          </div>
          <div>
            <strong>CittaMind</strong>
            <span>Agent OS</span>
          </div>
        </div>
        <nav className="nav-list">
          <a className="nav-item active" href="#workspace">
            <Activity aria-hidden="true" size={17} />
            {t.nav.workspace}
          </a>
          <a className="nav-item" href="#tasks">
            <ListChecks aria-hidden="true" size={17} />
            {t.nav.tasks}
          </a>
          <a className="nav-item" href="#capabilities">
            <Boxes aria-hidden="true" size={17} />
            {t.nav.capabilities}
          </a>
          <a className="nav-item" href="#traces">
            <ShieldCheck aria-hidden="true" size={17} />
            {t.nav.traces}
          </a>
        </nav>
      </aside>

      <section className="main-column" id="workspace">
        <header className="topbar">
          <div>
            <p className="eyebrow">{t.header.eyebrow}</p>
            <h1>{t.header.title}</h1>
            <p className="subtitle">{t.header.subtitle}</p>
          </div>
          <div className="header-actions">
            <div className="language-switch" aria-label={t.languageLabel}>
              <Globe2 aria-hidden="true" size={16} />
              <button
                className={locale === "zh" ? "active" : ""}
                type="button"
                onClick={() => setLocale("zh")}
              >
                {t.languageChinese}
              </button>
              <button
                className={locale === "en" ? "active" : ""}
                type="button"
                onClick={() => setLocale("en")}
              >
                {t.languageEnglish}
              </button>
            </div>
            <span className="system-pill">
              <CheckCircle2 aria-hidden="true" size={15} />
              {t.status[status]}
            </span>
          </div>
        </header>

        <div className="metrics" aria-label="workspace status">
          {metrics.map((item) => {
            const Icon = item.icon;
            return (
              <div className="metric" key={item.label}>
                <Icon aria-hidden="true" size={17} />
                <span>{item.label}</span>
                <strong>{item.value}</strong>
              </div>
            );
          })}
        </div>

        <section className="workspace-grid">
          <ChatPanel
            copy={t}
            onTraces={(nextTraces) => {
              setTraces(nextTraces);
              refreshTasks().catch(() => undefined);
            }}
          />
          <TaskPanel copy={t} tasks={tasks} onRefresh={refreshTasks} />
          <ToolTracePanel copy={t} traces={traces} />
          <CapabilityGrid copy={t} capabilities={capabilities} onTrace={setTraces} />
        </section>
      </section>
    </main>
  );
}
