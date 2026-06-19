"use client";

import { useEffect, useMemo, useState } from "react";
import { Activity, Boxes, BrainCircuit, ListChecks } from "lucide-react";
import { ChatPanel } from "../components/ChatPanel";
import { TaskPanel } from "../components/TaskPanel";
import { ToolTracePanel } from "../components/ToolTracePanel";
import { CapabilityGrid } from "../components/CapabilityGrid";
import { api, type Capability, type HealthResponse, type Task, type ToolTrace } from "../lib/api";

export default function Home() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [capabilities, setCapabilities] = useState<Capability[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [traces, setTraces] = useState<ToolTrace[]>([]);
  const [status, setStatus] = useState("Connecting");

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
        setStatus("Online");
      })
      .catch(() => {
        if (!mounted) return;
        setStatus("Backend unavailable");
      });
    return () => {
      mounted = false;
    };
  }, []);

  const metrics = useMemo(
    () => [
      { label: "API", value: status, icon: Activity },
      { label: "Provider", value: health?.minimax_mode ?? "mock", icon: BrainCircuit },
      { label: "Capabilities", value: String(capabilities.length), icon: Boxes },
      { label: "Tasks", value: String(tasks.length), icon: ListChecks }
    ],
    [capabilities.length, health?.minimax_mode, status, tasks.length]
  );

  return (
    <main className="shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Internal Agent Workspace</p>
          <h1>CittaMind</h1>
          <p className="subtitle">Internal AI Agent Workspace for cc-mini and MiniMax multimodal capabilities.</p>
        </div>
        <div className="metrics" aria-label="workspace status">
          {metrics.map((item) => {
            const Icon = item.icon;
            return (
              <div className="metric" key={item.label}>
                <Icon aria-hidden="true" size={16} />
                <span>{item.label}</span>
                <strong>{item.value}</strong>
              </div>
            );
          })}
        </div>
      </header>

      <section className="workspace-grid">
        <ChatPanel
          onTraces={(nextTraces) => {
            setTraces(nextTraces);
            refreshTasks().catch(() => undefined);
          }}
        />
        <TaskPanel tasks={tasks} onRefresh={refreshTasks} />
        <ToolTracePanel traces={traces} />
        <CapabilityGrid capabilities={capabilities} onTrace={setTraces} />
      </section>
    </main>
  );
}
