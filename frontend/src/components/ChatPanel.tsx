"use client";

import { useEffect, useMemo, useRef, useState, type ChangeEvent, type DragEvent, type KeyboardEvent } from "react";
import {
  Bot,
  Check,
  Clipboard,
  Code2,
  File as FileIcon,
  Image,
  LoaderCircle,
  Mic,
  Music,
  Paperclip,
  RefreshCcw,
  Search,
  Send,
  Sparkles,
  Square,
  Video,
  WandSparkles,
  Workflow,
  X
} from "lucide-react";
import { MarkdownContent } from "./MarkdownContent";
import {
  api,
  type Artifact,
  type Attachment,
  type Capability,
  type Conversation,
  type ConversationMessage,
  type ToolTrace
} from "../lib/api";
import type { AppCopy, Locale } from "../lib/i18n";

type PendingAttachment = { id: string; file: File; preview?: string };

const createLocalId = () => {
  if (typeof globalThis.crypto?.randomUUID === "function") {
    return globalThis.crypto.randomUUID();
  }
  return `${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`;
};

const capabilityIcons: Record<string, typeof Bot> = {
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
const capabilityCopyKey = (id: string): CapabilityCopyKey => id in capabilityIcons ? (id as CapabilityCopyKey) : "chat";

const optimisticMessage = (
  role: "user" | "agent",
  content: string,
  attachments: Attachment[] = [],
  artifacts: Artifact[] = []
): ConversationMessage => ({
  id: `local_${createLocalId()}`,
  role,
  content,
  created_at: new Date().toISOString(),
  attachments,
  artifacts
});

const resultArtifact = (name: string, result: Record<string, unknown>): Artifact => ({
  name: `${name}.json`,
  kind: "data",
  url: `data:application/json;charset=utf-8,${encodeURIComponent(JSON.stringify(result, null, 2))}`,
  mime_type: "application/json"
});

function capabilityContent(name: string, result: Record<string, unknown>) {
  const text = [result.text, result.observation, result.note].find((value) => typeof value === "string");
  return typeof text === "string" ? text : `## ${name}\n\n任务已完成，结果已整理为可下载产物。`;
}

function AttachmentCards({ attachments }: { attachments: Attachment[] }) {
  if (!attachments.length) return null;
  return (
    <div className="attachment-grid">
      {attachments.map((attachment) => attachment.mime_type.startsWith("image/") ? (
        <a className="image-attachment" href={attachment.url} target="_blank" rel="noreferrer" key={attachment.id}>
          <img src={attachment.url} alt={attachment.name} />
          <span>{attachment.name}</span>
        </a>
      ) : (
        <a className="file-attachment" href={attachment.url} download={attachment.name} key={attachment.id}>
          <FileIcon size={17} />
          <span><strong>{attachment.name}</strong><small>{Math.max(1, Math.round(attachment.size / 1024))} KB</small></span>
        </a>
      ))}
    </div>
  );
}

function ArtifactCards({ artifacts }: { artifacts: Artifact[] }) {
  if (!artifacts.length) return null;
  return (
    <div className="artifact-grid message-artifacts">
      {artifacts.map((artifact, index) => artifact.kind === "image" ? (
        <a className="image-attachment" href={artifact.url} target="_blank" rel="noreferrer" key={`${artifact.url}-${index}`}>
          <img src={artifact.url} alt={artifact.name} />
          <span>{artifact.name}</span>
        </a>
      ) : (
        <a href={artifact.url} target="_blank" rel="noreferrer" download={artifact.kind === "file" || artifact.kind === "data" ? artifact.name : undefined} key={`${artifact.url}-${index}`}>
          <FileIcon size={17} /><span><strong>{artifact.name}</strong><small>{artifact.mime_type}</small></span>
        </a>
      ))}
    </div>
  );
}

export function ChatPanel({
  locale,
  copy,
  capabilities,
  conversation,
  onEnsureConversation,
  onConversationUpdated,
  onTraces,
  onStage
}: {
  locale: Locale;
  copy: AppCopy;
  capabilities: Capability[];
  conversation: Conversation | null;
  onEnsureConversation: () => Promise<Conversation>;
  onConversationUpdated: (sessionId: string) => Promise<void>;
  onTraces: (traces: ToolTrace[]) => void;
  onStage: (stage: string | null) => void;
}) {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState<ConversationMessage[]>(conversation?.messages ?? []);
  const [selectedCapabilityId, setSelectedCapabilityId] = useState("chat");
  const [toolsOpen, setToolsOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [pendingAttachments, setPendingAttachments] = useState<PendingAttachment[]>([]);
  const [dragging, setDragging] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const conversationRef = useRef<HTMLDivElement | null>(null);
  const zh = locale === "zh";

  useEffect(() => setMessages(conversation?.messages ?? []), [conversation?.id, conversation?.updated_at]);
  useEffect(() => {
    const node = conversationRef.current;
    if (node) node.scrollTo({ top: node.scrollHeight, behavior: "smooth" });
  }, [messages, loading]);

  const selectedCapability = useMemo(
    () => capabilities.find((capability) => capability.id === selectedCapabilityId),
    [capabilities, selectedCapabilityId]
  );
  const capabilityId = selectedCapability?.id ?? "chat";
  const selectedKey = capabilityCopyKey(capabilityId);
  const SelectedIcon = capabilityIcons[capabilityId] ?? Bot;

  const queueFiles = (files: File[]) => {
    const accepted = files.filter((file) => file.size <= 15 * 1024 * 1024).slice(0, 4 - pendingAttachments.length);
    setPendingAttachments((current) => [
      ...current,
      ...accepted.map((file) => ({
        id: createLocalId(),
        file,
        preview: file.type.startsWith("image/") ? URL.createObjectURL(file) : undefined
      }))
    ]);
  };

  const removePending = (id: string) => {
    setPendingAttachments((current) => {
      const item = current.find((entry) => entry.id === id);
      if (item?.preview) URL.revokeObjectURL(item.preview);
      return current.filter((entry) => entry.id !== id);
    });
  };

  const updateAgentDraft = (id: string, content: string | ((current: string) => string)) => {
    setMessages((current) => current.map((item) => item.id === id
      ? { ...item, content: typeof content === "function" ? content(item.content) : content }
      : item));
  };

  const send = async (override?: string) => {
    const trimmed = (override ?? message).trim();
    if ((!trimmed && !pendingAttachments.length) || loading) return;

    setLoading(true);
    setToolsOpen(false);
    onTraces([]);
    onStage("planning");
    const controller = new AbortController();
    abortRef.current = controller;
    let activeConversation: Conversation | null = null;

    try {
      activeConversation = conversation ?? await onEnsureConversation();
      const attachments = await Promise.all(pendingAttachments.map((item) => api.uploadAttachment(item.file)));
      pendingAttachments.forEach((item) => item.preview && URL.revokeObjectURL(item.preview));
      setPendingAttachments([]);
      setMessage("");

      const prompt = trimmed || (zh ? "请分析附件内容。" : "Please analyze the attachments.");
      const userEntry = optimisticMessage("user", prompt, attachments);
      const agentEntry = optimisticMessage("agent", "");
      setMessages((current) => [...current, userEntry, agentEntry]);

      if (["chat", "coding_agent", "project_automation"].includes(capabilityId)) {
        const streamTraces: ToolTrace[] = [];
        await api.streamChat(
          { message: prompt, session_id: activeConversation.id, project_id: activeConversation.project_id, attachments },
          {
            onStatus: ({ stage }) => onStage(stage),
            onTrace: (trace) => {
              streamTraces.push(trace);
              onTraces([...streamTraces]);
            },
            onToken: (content) => updateAgentDraft(agentEntry.id, (current) => current + content),
            onComplete: (response) => {
              updateAgentDraft(agentEntry.id, response.answer);
              onTraces(response.tool_traces);
            }
          },
          controller.signal
        );
      } else if (capabilityId === "web_research") {
        await api.appendMessage(activeConversation.id, { role: "user", content: prompt, attachments });
        onStage("executing");
        const response = await api.webResearch(prompt);
        const citations: Artifact[] = response.results.flatMap((item, index) => {
          const url = typeof item.url === "string" ? item.url : "";
          return url.startsWith("http") ? [{ name: String(item.title ?? `Source ${index + 1}`), kind: "link" as const, url, mime_type: "text/html" }] : [];
        });
        const content = response.results.map((item, index) => `### ${index + 1}. ${String(item.title ?? "Result")}\n\n${String(item.snippet ?? "")}\n\n${typeof item.url === "string" && item.url.startsWith("http") ? `[查看来源](${item.url})` : ""}`).join("\n\n");
        updateAgentDraft(agentEntry.id, content);
        setMessages((current) => current.map((item) => item.id === agentEntry.id ? { ...item, artifacts: citations } : item));
        onTraces(response.tool_traces);
        await api.appendMessage(activeConversation.id, { role: "agent", content, artifacts: citations });
      } else {
        await api.appendMessage(activeConversation.id, { role: "user", content: prompt, attachments });
        onStage("executing");
        const inputs = attachments[0] ? { image_url: attachments[0].url } : {};
        const response = await api.runCapability(capabilityId, prompt, inputs);
        const name = copy.capabilities.names[selectedKey];
        const content = capabilityContent(name, response.result);
        const assetUrl = typeof response.result.asset_url === "string" ? response.result.asset_url : "";
        const artifacts: Artifact[] = assetUrl.startsWith("http") || assetUrl.startsWith("/")
          ? [{ name, kind: capabilityId === "image_generation" ? "image" : "file", url: assetUrl, mime_type: "application/octet-stream" }]
          : [resultArtifact(name, response.result)];
        updateAgentDraft(agentEntry.id, content);
        setMessages((current) => current.map((item) => item.id === agentEntry.id ? { ...item, artifacts } : item));
        onTraces(response.tool_traces);
        await api.appendMessage(activeConversation.id, { role: "agent", content, artifacts });
      }

      await onConversationUpdated(activeConversation.id);
    } catch (error) {
      if ((error as Error).name !== "AbortError") {
        const content = `${copy.chat.backendDown}\n\n${error instanceof Error ? error.message : ""}`.trim();
        setMessages((current) => current.some((item) => item.role === "agent" && !item.content)
          ? current.map((item) => item.role === "agent" && !item.content ? { ...item, content } : item)
          : [...current, optimisticMessage("agent", content)]);
      }
    } finally {
      abortRef.current = null;
      setLoading(false);
      onStage(null);
    }
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void send();
    }
  };

  const handleFiles = (event: ChangeEvent<HTMLInputElement>) => {
    queueFiles(Array.from(event.target.files ?? []));
    event.target.value = "";
  };

  const handleDrop = (event: DragEvent) => {
    event.preventDefault();
    setDragging(false);
    queueFiles(Array.from(event.dataTransfer.files));
  };

  const lastUserMessage = [...messages].reverse().find((item) => item.role === "user");

  return (
    <section className="chat-workspace" aria-label={copy.chat.title} onDragEnter={() => setDragging(true)}>
      {dragging ? (
        <div className="drop-overlay" onDragOver={(event) => event.preventDefault()} onDragLeave={() => setDragging(false)} onDrop={handleDrop}>
          <Paperclip size={24} /><strong>{zh ? "松开以上传文件" : "Drop files to attach"}</strong><span>{zh ? "单个文件最大 15 MB" : "15 MB maximum per file"}</span>
        </div>
      ) : null}

      <div className="conversation" ref={conversationRef} role="log" aria-live="polite">
        {messages.length === 0 ? (
          <div className="chat-welcome">
            <div className="welcome-mark"><Sparkles aria-hidden="true" size={23} /></div>
            <h1>{copy.header.title}</h1>
            <p>{copy.chat.initial}</p>
            <div className="starter-grid">
              {copy.chat.starters.map((starter) => (
                <button key={starter.title} type="button" onClick={() => void send(starter.prompt)}>
                  <span>{starter.title}</span><small>{starter.description}</small>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="message-list">
            {messages.map((item, index) => (
              <article className={`chat-message ${item.role}`} key={item.id}>
                {item.role === "agent" ? <span className="message-avatar" aria-hidden="true"><Sparkles size={16} /></span> : null}
                <div className="message-body">
                  <AttachmentCards attachments={item.attachments ?? []} />
                  {item.content ? <MarkdownContent content={item.content} /> : loading && item.role === "agent" ? <div className="loading-message"><LoaderCircle size={17} />{copy.chat.running}</div> : null}
                  <ArtifactCards artifacts={item.artifacts ?? []} />
                  {item.role === "agent" && item.content ? (
                    <div className="message-actions">
                      <button type="button" onClick={() => void navigator.clipboard.writeText(item.content)} title={zh ? "复制" : "Copy"}><Clipboard size={14} /></button>
                      {index === messages.length - 1 && lastUserMessage ? <button type="button" onClick={() => void send(lastUserMessage.content)} title={zh ? "重新生成" : "Regenerate"}><RefreshCcw size={14} /></button> : null}
                    </div>
                  ) : null}
                </div>
              </article>
            ))}
          </div>
        )}
      </div>

      <div className="composer-zone">
        <div className="composer-wrap">
          {toolsOpen ? (
            <div className="tool-popover" role="dialog" aria-label={copy.capabilities.title}>
              <div className="tool-popover-header"><strong>{copy.capabilities.title}</strong><button className="icon-button quiet" onClick={() => setToolsOpen(false)} aria-label={copy.common.close}><X size={17} /></button></div>
              <div className="tool-options">
                {capabilities.map((capability) => {
                  const Icon = capabilityIcons[capability.id] ?? Bot;
                  const key = capabilityCopyKey(capability.id);
                  const selected = capability.id === capabilityId;
                  return (
                    <button className={`tool-option ${selected ? "selected" : ""}`} type="button" key={capability.id} onClick={() => { setSelectedCapabilityId(capability.id); setToolsOpen(false); }}>
                      <span className="tool-icon"><Icon size={18} /></span>
                      <span><strong>{copy.capabilities.names[key]}</strong><small>{copy.capabilities.descriptions[key]}</small></span>
                      {selected ? <Check className="tool-check" size={15} /> : null}
                    </button>
                  );
                })}
              </div>
            </div>
          ) : null}

          {pendingAttachments.length ? (
            <div className="pending-attachments">
              {pendingAttachments.map((item) => <div key={item.id}>{item.preview ? <img src={item.preview} alt="" /> : <FileIcon size={17} />}<span>{item.file.name}</span><button onClick={() => removePending(item.id)} aria-label={zh ? "移除附件" : "Remove attachment"}><X size={13} /></button></div>)}
            </div>
          ) : null}

          <div className="composer-shell">
            <textarea
              rows={1}
              value={message}
              placeholder={copy.chat.placeholder}
              onChange={(event) => {
                setMessage(event.target.value);
                event.target.style.height = "auto";
                event.target.style.height = `${Math.min(event.target.scrollHeight, 180)}px`;
              }}
              onKeyDown={handleKeyDown}
              aria-label={copy.chat.inputLabel}
            />
            <div className="composer-toolbar">
              <div className="composer-tools">
                <input ref={fileInputRef} type="file" multiple hidden onChange={handleFiles} />
                <button className="icon-button" type="button" onClick={() => fileInputRef.current?.click()} title={zh ? "上传文件" : "Attach files"}><Paperclip size={18} /></button>
                <button className="capability-chip" type="button" onClick={() => setToolsOpen(!toolsOpen)} aria-expanded={toolsOpen}><SelectedIcon size={15} /><span>{copy.capabilities.names[selectedKey]}</span></button>
              </div>
              <div className="composer-submit">
                <span>{zh ? "Enter 发送 · Shift+Enter 换行" : "Enter to send · Shift+Enter for new line"}</span>
                {loading ? (
                  <button className="stop-button" type="button" onClick={() => abortRef.current?.abort()} title={zh ? "停止生成" : "Stop"}><Square size={15} /></button>
                ) : (
                  <button className="send-button" onClick={() => void send()} disabled={!message.trim() && !pendingAttachments.length} type="button" title={copy.chat.send}><Send size={17} /></button>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
