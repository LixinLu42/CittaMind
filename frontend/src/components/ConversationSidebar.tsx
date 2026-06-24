import { FolderKanban, Globe2, LogOut, MessageSquare, Plus, Trash2, UserRound, X } from "lucide-react";
import type { ConversationSummary } from "../lib/api";
import type { Locale } from "../lib/i18n";

export function ConversationSidebar({
  locale,
  conversations,
  activeId,
  open,
  onClose,
  onNew,
  onSelect,
  onDelete,
  onLocaleChange,
  onLogout
}: {
  locale: Locale;
  conversations: ConversationSummary[];
  activeId?: string;
  open: boolean;
  onClose: () => void;
  onNew: () => void;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
  onLocaleChange: (locale: Locale) => void;
  onLogout: () => void;
}) {
  const zh = locale === "zh";
  return (
    <aside className={`conversation-sidebar ${open ? "mobile-open" : ""}`} aria-label={zh ? "会话列表" : "Conversations"}>
      <div className="sidebar-mobile-header">
        <strong>{zh ? "工作区" : "Workspace"}</strong>
        <button className="icon-button quiet" onClick={onClose} aria-label={zh ? "关闭" : "Close"}><X size={18} /></button>
      </div>
      <button className="new-chat-button" type="button" onClick={onNew}>
        <Plus size={17} />
        {zh ? "新建对话" : "New conversation"}
      </button>
      <div className="project-card">
        <span className="project-icon"><FolderKanban size={16} /></span>
        <span><small>{zh ? "当前项目" : "Current project"}</small><strong>CittaMind</strong></span>
      </div>
      <div className="sidebar-section-title">{zh ? "最近对话" : "Recent"}</div>
      <div className="conversation-items">
        {conversations.length ? conversations.map((conversation) => (
          <button
            className={`conversation-item ${conversation.id === activeId ? "active" : ""}`}
            type="button"
            key={conversation.id}
            onClick={() => onSelect(conversation.id)}
          >
            <MessageSquare size={15} />
            <span>
              <strong>{conversation.title}</strong>
              <small>{conversation.message_count} {zh ? "条消息" : "messages"}</small>
            </span>
            <span
              className="conversation-delete"
              role="button"
              tabIndex={0}
              title={zh ? "删除" : "Delete"}
              onClick={(event) => { event.stopPropagation(); onDelete(conversation.id); }}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") {
                  event.preventDefault();
                  event.stopPropagation();
                  onDelete(conversation.id);
                }
              }}
            ><Trash2 size={14} /></span>
          </button>
        )) : <div className="sidebar-empty">{zh ? "暂无对话" : "No conversations"}</div>}
      </div>
      <div className="sidebar-footer">
        <div className="sidebar-account-row">
          <span className="account-chip" title="meta123">
            <span className="account-avatar"><UserRound size={14} /></span>
            <strong>meta123</strong>
          </span>
          <button className="icon-button logout-button" type="button" onClick={onLogout} title={zh ? "退出登录" : "Sign out"} aria-label={zh ? "退出登录" : "Sign out"}><LogOut size={15} /></button>
        </div>
        <div className="sidebar-language-control" aria-label={zh ? "语言" : "Language"}>
          <Globe2 size={14} />
          <button className={locale === "zh" ? "active" : ""} onClick={() => onLocaleChange("zh")} type="button">中文</button>
          <button className={locale === "en" ? "active" : ""} onClick={() => onLocaleChange("en")} type="button">EN</button>
        </div>
      </div>
    </aside>
  );
}
