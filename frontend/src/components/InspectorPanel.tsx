import { Activity, CheckCircle2, Clock3, FileOutput, ListTodo, X } from "lucide-react";
import { useState } from "react";
import type { Artifact, Task, ToolTrace } from "../lib/api";
import type { Locale } from "../lib/i18n";

type InspectorTab = "activity" | "tasks" | "artifacts";

export function InspectorPanel({
  locale,
  tasks,
  traces,
  artifacts,
  stage,
  open,
  onClose
}: {
  locale: Locale;
  tasks: Task[];
  traces: ToolTrace[];
  artifacts: Artifact[];
  stage: string | null;
  open: boolean;
  onClose: () => void;
}) {
  const [tab, setTab] = useState<InspectorTab>("activity");
  const zh = locale === "zh";
  const stageLabel: Record<string, string> = zh
    ? { planning: "正在规划", executing: "正在调用能力", responding: "正在生成回答" }
    : { planning: "Planning", executing: "Using capabilities", responding: "Writing response" };

  return (
    <aside className={`inspector-panel ${open ? "mobile-open" : ""}`} aria-label={zh ? "执行面板" : "Inspector"}>
      <div className="inspector-header">
        <div><small>CittaMind</small><strong>{zh ? "执行面板" : "Inspector"}</strong></div>
        <button className="icon-button quiet inspector-close" onClick={onClose} aria-label={zh ? "关闭" : "Close"}><X size={18} /></button>
      </div>
      <div className="inspector-tabs">
        <button className={tab === "activity" ? "active" : ""} onClick={() => setTab("activity")}><Activity size={15} />{zh ? "执行" : "Activity"}</button>
        <button className={tab === "tasks" ? "active" : ""} onClick={() => setTab("tasks")}><ListTodo size={15} />{zh ? "任务" : "Tasks"}</button>
        <button className={tab === "artifacts" ? "active" : ""} onClick={() => setTab("artifacts")}><FileOutput size={15} />{zh ? "产物" : "Artifacts"}</button>
      </div>
      <div className="inspector-content">
        {tab === "activity" ? (
          <div className="timeline">
            {stage ? <div className="timeline-item running"><span><Clock3 size={14} /></span><div><strong>{stageLabel[stage] ?? stage}</strong><p>{zh ? "执行进行中" : "In progress"}</p></div></div> : null}
            {traces.map((trace) => (
              <div className="timeline-item" key={trace.id}>
                <span><CheckCircle2 size={14} /></span>
                <div><strong>{trace.tool.replaceAll("_", " ")}</strong><p>{trace.output_summary}</p><small>{trace.duration_ms} ms</small></div>
              </div>
            ))}
            {!stage && !traces.length ? <div className="panel-empty">{zh ? "开始对话后，这里会实时显示执行步骤。" : "Execution steps will appear here."}</div> : null}
          </div>
        ) : null}
        {tab === "tasks" ? (
          <div className="inspector-list">
            {tasks.map((task) => <article key={task.id}><small>{new Date(task.created_at).toLocaleString(zh ? "zh-CN" : "en-US")}</small><strong>{task.title}</strong><p>{task.summary}</p></article>)}
            {!tasks.length ? <div className="panel-empty">{zh ? "暂无任务" : "No tasks"}</div> : null}
          </div>
        ) : null}
        {tab === "artifacts" ? (
          <div className="artifact-grid inspector-artifacts">
            {artifacts.map((artifact, index) => <ArtifactCard artifact={artifact} key={`${artifact.url}-${index}`} />)}
            {!artifacts.length ? <div className="panel-empty">{zh ? "生成的文件、图片和链接会集中显示在这里。" : "Generated files, images, and links will appear here."}</div> : null}
          </div>
        ) : null}
      </div>
    </aside>
  );
}

function ArtifactCard({ artifact }: { artifact: Artifact }) {
  if (artifact.kind === "image") {
    return (
      <a className="image-attachment" href={artifact.url} target="_blank" rel="noreferrer">
        <img src={artifact.url} alt={artifact.name} />
        <span>{artifact.name}</span>
      </a>
    );
  }

  if (artifact.mime_type.startsWith("audio/")) {
    return (
      <div className="media-artifact audio-artifact">
        <audio controls src={artifact.url} preload="metadata" />
        <a href={artifact.url} download={artifact.name}><strong>{artifact.name}</strong><small>{artifact.mime_type}</small></a>
      </div>
    );
  }

  if (artifact.mime_type.startsWith("video/")) {
    return (
      <div className="media-artifact video-artifact">
        <video controls src={artifact.url} preload="metadata" />
        <a href={artifact.url} download={artifact.name}><strong>{artifact.name}</strong><small>{artifact.mime_type}</small></a>
      </div>
    );
  }

  return (
    <a href={artifact.url} target="_blank" rel="noreferrer" download={artifact.kind === "file" || artifact.kind === "data" ? artifact.name : undefined}>
      <FileOutput size={17} /><span><strong>{artifact.name}</strong><small>{artifact.mime_type}</small></span>
    </a>
  );
}
