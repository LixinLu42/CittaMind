"use client";

import {
  Bot,
  Code2,
  Image,
  Mic,
  Music,
  Search,
  Video,
  WandSparkles,
  Workflow
} from "lucide-react";
import { api, type Capability, type ToolTrace } from "../lib/api";
import type { AppCopy } from "../lib/i18n";

const icons: Record<string, typeof Bot> = {
  chat: Bot,
  vision: WandSparkles,
  image_generation: Image,
  video_generation: Video,
  speech: Mic,
  music: Music,
  coding_agent: Code2,
  project_automation: Workflow,
  web_research: Search
};

type CapabilityCopyKey = keyof AppCopy["capabilities"]["names"];

const isCapabilityCopyKey = (id: string): id is CapabilityCopyKey => id in icons;

export function CapabilityGrid({
  copy,
  capabilities,
  onTrace
}: {
  copy: AppCopy;
  capabilities: Capability[];
  onTrace: (traces: ToolTrace[]) => void;
}) {
  const run = async (capability: Capability) => {
    const promptKey = isCapabilityCopyKey(capability.id) ? capability.id : "chat";
    const prompt = copy.capabilities.prompts[promptKey];

    if (capability.id === "web_research") {
      const response = await api.webResearch(prompt);
      onTrace(response.tool_traces);
      return;
    }

    const runnable = ["chat", "vision", "image_generation", "video_generation", "speech", "music"];
    if (runnable.includes(capability.id)) {
      const response = await api.runCapability(capability.id, prompt);
      onTrace(response.tool_traces);
      return;
    }

    const response = await api.chat(prompt);
    onTrace(response.tool_traces);
  };
  const modeLabel = (mode: string) => (mode === "production_ready" || mode === "production" ? copy.status.realReady : copy.status.sandbox);

  return (
    <section className="panel capability-panel" id="capabilities">
      <div className="panel-header">
        <div className="panel-title">
          <Workflow aria-hidden="true" size={20} />
          <h2>{copy.capabilities.title}</h2>
        </div>
        <span className="tag">{copy.capabilities.active(capabilities.length)}</span>
      </div>
      <div className="panel-body">
        {capabilities.length === 0 ? (
          <div className="empty-state">{copy.capabilities.empty}</div>
        ) : (
          <div className="capability-grid">
            {capabilities.map((capability) => {
              const Icon = icons[capability.id] ?? Bot;
              const copyKey = isCapabilityCopyKey(capability.id) ? capability.id : "chat";
              return (
                <article className="capability-card" key={capability.id}>
                  <div className="capability-top">
                    <Icon aria-hidden="true" size={22} />
                    <span className="tag">{modeLabel(capability.mode)}</span>
                  </div>
                  <h3>{copy.capabilities.names[copyKey]}</h3>
                  <p>{copy.capabilities.descriptions[copyKey]}</p>
                  <button className="secondary-button" type="button" onClick={() => run(capability)}>
                    <WandSparkles aria-hidden="true" size={15} />
                    {copy.capabilities.run}
                  </button>
                </article>
              );
            })}
          </div>
        )}
      </div>
    </section>
  );
}
