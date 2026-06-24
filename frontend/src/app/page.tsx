"use client";

import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { CheckCircle2, Gauge, Globe2, Layers3, LoaderCircle, LogOut, PanelLeft, PanelRight, UserRound, WifiOff } from "lucide-react";
import { ChatPanel } from "../components/ChatPanel";
import { ConversationSidebar } from "../components/ConversationSidebar";
import { InspectorPanel } from "../components/InspectorPanel";
import {
  api,
  type Capability,
  type Conversation,
  type ConversationSummary,
  type Task,
  type ToolTrace,
  type UsageQuota
} from "../lib/api";
import { dictionaries, type Locale } from "../lib/i18n";

export default function Home() {
  const [locale, setLocale] = useState<Locale>("zh");
  const [authStatus, setAuthStatus] = useState<"checking" | "authenticated" | "anonymous">("checking");
  const [loginUsername, setLoginUsername] = useState("meta123");
  const [loginPassword, setLoginPassword] = useState("");
  const [loginError, setLoginError] = useState("");
  const [loggingIn, setLoggingIn] = useState(false);
  const [capabilities, setCapabilities] = useState<Capability[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [traces, setTraces] = useState<ToolTrace[]>([]);
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [conversation, setConversation] = useState<Conversation | null>(null);
  const [usageQuota, setUsageQuota] = useState<UsageQuota | null>(null);
  const [status, setStatus] = useState<"connecting" | "online" | "unavailable">("connecting");
  const [stage, setStage] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [inspectorOpen, setInspectorOpen] = useState(false);
  const conversationIdRef = useRef<string | null>(null);
  const refreshActiveConversationRef = useRef<(sessionId: string) => Promise<Conversation | null>>(async () => null);
  const t = dictionaries[locale];

  const resetWorkspace = () => {
    setCapabilities([]);
    setTasks([]);
    setTraces([]);
    setConversations([]);
    setConversation(null);
    setUsageQuota(null);
    setStage(null);
  };

  const updateUrl = (sessionId?: string) => {
    const url = new URL(window.location.href);
    if (sessionId) url.searchParams.set("session", sessionId);
    else url.searchParams.delete("session");
    window.history.replaceState({}, "", url);
    if (sessionId) window.localStorage.setItem("cittamind:last-session", sessionId);
    else window.localStorage.removeItem("cittamind:last-session");
  };

  const refreshConversations = async () => {
    const response = await api.conversations();
    setConversations(response.conversations);
    return response.conversations;
  };

  const refreshUsage = async () => {
    const quota = await api.usage();
    setUsageQuota(quota);
    return quota;
  };

  const selectConversation = async (sessionId: string) => {
    const next = await api.conversation(sessionId);
    setConversation(next);
    setTraces([]);
    updateUrl(sessionId);
    setSidebarOpen(false);
  };

  const createConversation = async () => {
    const created = await api.createConversation(locale === "zh" ? "新对话" : "New conversation");
    setConversation(created);
    setTraces([]);
    updateUrl(created.id);
    await refreshConversations();
    setSidebarOpen(false);
    return created;
  };

  const deleteConversation = async (sessionId: string) => {
    if (!window.confirm(locale === "zh" ? "删除这个对话？" : "Delete this conversation?")) return;
    await api.deleteConversation(sessionId);
    const remaining = await refreshConversations();
    if (conversation?.id === sessionId) {
      if (remaining[0]) await selectConversation(remaining[0].id);
      else {
        setConversation(null);
        updateUrl();
      }
    }
  };

  const refreshActiveConversation = async (sessionId: string) => {
    const [nextConversation] = await Promise.all([
      api.conversation(sessionId),
      refreshConversations(),
      api.tasks().then((response) => setTasks(response.tasks)),
      refreshUsage().catch(() => null)
    ]);
    setConversation(nextConversation);
    return nextConversation;
  };

  const refreshServiceStatus = async () => {
    setStatus((current) => current === "online" ? current : "connecting");
    try {
      await api.health();
      setStatus("online");
      return true;
    } catch {
      setStatus("unavailable");
      return false;
    }
  };

  const loadWorkspace = async (isMounted: () => boolean = () => true) => {
    const [capabilityResult, taskResult, conversationResult, usageResult] = await Promise.allSettled([
      api.capabilities(),
      api.tasks(),
      api.conversations(),
      api.usage()
    ]);
    if (!isMounted()) return;
    if (capabilityResult.status === "fulfilled") setCapabilities(capabilityResult.value.capabilities);
    if (taskResult.status === "fulfilled") setTasks(taskResult.value.tasks);
    if (usageResult.status === "fulfilled") setUsageQuota(usageResult.value);
    const conversationSummaries = conversationResult.status === "fulfilled" ? conversationResult.value.conversations : [];
    if (conversationResult.status === "fulfilled") setConversations(conversationSummaries);
    const querySession = new URLSearchParams(window.location.search).get("session");
    const savedSession = window.localStorage.getItem("cittamind:last-session");
    const target = querySession ?? savedSession ?? conversationSummaries[0]?.id;
    if (target) {
      try {
        const restored = await api.conversation(target);
        if (isMounted()) {
          setConversation(restored);
          updateUrl(restored.id);
        }
      } catch {
        updateUrl();
      }
    }
  };

  const handleLogin = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (loggingIn) return;
    setLoggingIn(true);
    setLoginError("");
    try {
      const session = await api.login(loginUsername.trim(), loginPassword);
      if (!session.authenticated) throw new Error("Login failed");
      setAuthStatus("authenticated");
      setLoginPassword("");
      await loadWorkspace();
    } catch {
      setAuthStatus("anonymous");
      setLoginError(t.auth.invalid);
    } finally {
      setLoggingIn(false);
    }
  };

  const handleLogout = async () => {
    await api.logout().catch(() => undefined);
    resetWorkspace();
    updateUrl();
    setLoginPassword("");
    setAuthStatus("anonymous");
  };

  useEffect(() => {
    conversationIdRef.current = conversation?.id ?? null;
  }, [conversation?.id]);

  useEffect(() => {
    refreshActiveConversationRef.current = refreshActiveConversation;
  });

  useEffect(() => {
    let refreshing = false;
    const refreshVisibleConversation = () => {
      if (document.visibilityState === "hidden" || refreshing) return;
      void refreshServiceStatus();
      const sessionId = conversationIdRef.current;
      if (!sessionId) return;
      refreshing = true;
      refreshActiveConversationRef.current(sessionId)
        .catch(() => undefined)
        .finally(() => { refreshing = false; });
    };
    const refreshOnVisible = () => {
      if (document.visibilityState === "visible") refreshVisibleConversation();
    };

    document.addEventListener("visibilitychange", refreshOnVisible);
    window.addEventListener("focus", refreshVisibleConversation);
    window.addEventListener("online", refreshVisibleConversation);
    return () => {
      document.removeEventListener("visibilitychange", refreshOnVisible);
      window.removeEventListener("focus", refreshVisibleConversation);
      window.removeEventListener("online", refreshVisibleConversation);
    };
  }, []);

  useEffect(() => {
    let mounted = true;
    const savedLocale = window.localStorage.getItem("cittamind:locale");
    if (savedLocale === "zh" || savedLocale === "en") setLocale(savedLocale);

    void refreshServiceStatus();
    api.authSession()
      .then(async (session) => {
        if (!mounted) return;
        if (!session.authenticated) {
          resetWorkspace();
          setAuthStatus("anonymous");
          return;
        }
        setAuthStatus("authenticated");
        await loadWorkspace(() => mounted);
      })
      .catch(() => {
        if (!mounted) return;
        resetWorkspace();
        setAuthStatus("anonymous");
      });
    return () => { mounted = false; };
  }, []);

  const changeLocale = (next: Locale) => {
    setLocale(next);
    window.localStorage.setItem("cittamind:locale", next);
  };

  const artifacts = useMemo(
    () => conversation?.messages.flatMap((message) => message.artifacts ?? []) ?? [],
    [conversation]
  );

  const StatusIcon = status === "online" ? CheckCircle2 : status === "unavailable" ? WifiOff : LoaderCircle;
  const usageDepleted = Boolean(usageQuota && (
    usageQuota.points_remaining_5h <= 0
    || usageQuota.points_remaining_daily <= 0
    || usageQuota.points_remaining_weekly <= 0
  ));
  const usageTitle = usageQuota ? [
    `${t.usage.window5h}: ${usageQuota.points_remaining_5h}/${usageQuota.points_limit_5h}`,
    `${t.usage.daily}: ${usageQuota.points_remaining_daily}/${usageQuota.points_limit_daily}`,
  ].join(" · ") : "";

  if (authStatus !== "authenticated") {
    return (
      <main className="auth-page">
        <div className="auth-topbar">
          <span className={`connection-status ${status}`}><StatusIcon className={status === "connecting" ? "spinner" : ""} size={14} />{t.status[status]}</span>
          <div className="language-control" aria-label={t.languageLabel}>
            <Globe2 size={14} />
            <button className={locale === "zh" ? "active" : ""} onClick={() => changeLocale("zh")}>中文</button>
            <button className={locale === "en" ? "active" : ""} onClick={() => changeLocale("en")}>EN</button>
          </div>
        </div>
        <section className="auth-panel" aria-label={t.auth.title}>
          <span className="brand-symbol"><Layers3 size={18} /></span>
          <h1>{t.auth.title}</h1>
          <p>{t.auth.description}</p>
          {authStatus === "checking" ? (
            <div className="auth-checking"><LoaderCircle className="spinner" size={17} />{t.auth.checking}</div>
          ) : (
            <form className="auth-form" onSubmit={handleLogin}>
              <label>
                <span>{t.auth.username}</span>
                <input autoComplete="username" autoFocus value={loginUsername} onChange={(event) => setLoginUsername(event.target.value)} />
              </label>
              <label>
                <span>{t.auth.password}</span>
                <input autoComplete="current-password" type="password" value={loginPassword} onChange={(event) => setLoginPassword(event.target.value)} />
              </label>
              {loginError ? <p className="auth-error">{loginError}</p> : null}
              <button type="submit" disabled={loggingIn || !loginUsername.trim() || !loginPassword}>
                {loggingIn ? t.chat.running : t.auth.submit}
              </button>
            </form>
          )}
        </section>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <header className="app-header">
        <div className="brand"><span className="brand-symbol"><Layers3 size={18} /></span><strong>CittaMind</strong></div>
        <div className="header-conversation">
          <button className="mobile-panel-button" onClick={() => setSidebarOpen(true)} aria-label={locale === "zh" ? "打开会话" : "Open conversations"}><PanelLeft size={18} /></button>
          <div><small>{locale === "zh" ? "当前对话" : "Current conversation"}</small><strong>{conversation?.title ?? (locale === "zh" ? "新对话" : "New conversation")}</strong></div>
        </div>
        <div className="header-controls">
          <div className="header-control-group system-group">
            <span className={`connection-status status-pill ${status}`}><StatusIcon className={status === "connecting" ? "spinner" : ""} size={14} />{t.status[status]}</span>
            {usageQuota?.enabled ? (
              <span className={`usage-status ${usageDepleted ? "depleted" : ""}`} title={usageTitle}>
                <Gauge size={14} />
                <span>{t.usage.label}</span>
                <strong>{usageQuota.points_remaining_daily}/{usageQuota.points_limit_daily}</strong>
                <small>{t.usage.window5h} {usageQuota.points_remaining_5h}</small>
              </span>
            ) : null}
          </div>
          <div className="header-control-group account-group">
            <span className="account-chip" title="meta123"><span className="account-avatar"><UserRound size={14} /></span><strong>meta123</strong></span>
            <button className="icon-button logout-button" type="button" onClick={() => void handleLogout()} title={t.auth.logout} aria-label={t.auth.logout}><LogOut size={15} /></button>
          </div>
          <div className="header-control-group language-group">
            <div className="language-control" aria-label={t.languageLabel}>
              <Globe2 size={14} />
              <button className={locale === "zh" ? "active" : ""} onClick={() => changeLocale("zh")}>中文</button>
              <button className={locale === "en" ? "active" : ""} onClick={() => changeLocale("en")}>EN</button>
            </div>
          </div>
          <button className="mobile-panel-button" onClick={() => setInspectorOpen(true)} aria-label={locale === "zh" ? "打开执行面板" : "Open inspector"}><PanelRight size={18} /></button>
        </div>
      </header>

      <div className="workspace-layout">
        <ConversationSidebar
          locale={locale}
          conversations={conversations}
          activeId={conversation?.id}
          open={sidebarOpen}
          onClose={() => setSidebarOpen(false)}
          onNew={() => void createConversation()}
          onSelect={(id) => void selectConversation(id)}
          onDelete={(id) => void deleteConversation(id)}
        />

        <ChatPanel
          locale={locale}
          copy={t}
          capabilities={capabilities}
          conversation={conversation}
          onEnsureConversation={createConversation}
          onConversationUpdated={refreshActiveConversation}
          onTraces={setTraces}
          onStage={setStage}
          onUsageQuota={setUsageQuota}
        />

        <InspectorPanel
          locale={locale}
          tasks={tasks}
          traces={traces}
          artifacts={artifacts}
          stage={stage}
          open={inspectorOpen}
          onClose={() => setInspectorOpen(false)}
        />
      </div>

      {(sidebarOpen || inspectorOpen) ? <button className="mobile-scrim" onClick={() => { setSidebarOpen(false); setInspectorOpen(false); }} aria-label={t.common.close} /> : null}
    </main>
  );
}
