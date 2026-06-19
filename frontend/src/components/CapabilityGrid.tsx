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

const prompts: Record<string, string> = {
  chat: "Summarize the CittaMind local MVP capability routing.",
  vision: "Describe what a project architecture screenshot would show.",
  image_generation: "Generate an image concept for an internal AI workspace.",
  video_generation: "Generate a short video concept for automated project execution.",
  speech: "Create a short spoken status update for CittaMind.",
  music: "Create a calm focus music prompt for coding sessions.",
  coding_agent: "Inspect a codebase and propose a safe implementation plan.",
  project_automation: "Create a task workflow for local MVP verification.",
  web_research: "Search for current MiniMax API integration considerations."
};

export function CapabilityGrid({
  capabilities,
  onTrace
}: {
  capabilities: Capability[];
  onTrace: (traces: ToolTrace[]) => void;
}) {
  const run = async (capability: Capability) => {
    if (capability.id === "web_research") {
      const response = await api.webResearch(prompts[capability.id]);
      onTrace(response.tool_traces);
      return;
    }

    const runnable = ["chat", "vision", "image_generation", "video_generation", "speech", "music"];
    if (runnable.includes(capability.id)) {
      const response = await api.runCapability(capability.id, prompts[capability.id]);
      onTrace(response.tool_traces);
      return;
    }

    const response = await api.chat(prompts[capability.id] ?? capability.description);
    onTrace(response.tool_traces);
  };

  return (
    <section className="panel capability-panel">
      <div className="panel-header">
        <div className="panel-title">
          <Workflow aria-hidden="true" size={20} />
          <h2>Capability Grid</h2>
        </div>
        <span className="tag">{capabilities.length} active</span>
      </div>
      <div className="panel-body">
        {capabilities.length === 0 ? (
          <div className="empty-state">Waiting for capability metadata.</div>
        ) : (
          <div className="capability-grid">
            {capabilities.map((capability) => {
              const Icon = icons[capability.id] ?? Bot;
              return (
                <article className="capability-card" key={capability.id}>
                  <div className="capability-top">
                    <Icon aria-hidden="true" size={22} />
                    <span className="tag">{capability.mode}</span>
                  </div>
                  <h3>{capability.name}</h3>
                  <p>{capability.description}</p>
                  <button className="secondary-button" type="button" onClick={() => run(capability)}>
                    <WandSparkles aria-hidden="true" size={15} />
                    Run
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
