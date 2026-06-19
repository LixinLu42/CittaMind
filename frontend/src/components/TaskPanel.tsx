"use client";

import { RefreshCcw, ListTodo } from "lucide-react";
import type { Task } from "../lib/api";
import type { AppCopy } from "../lib/i18n";

const statusKey = (status: string): keyof AppCopy["tasks"] => {
  if (status === "completed" || status === "running" || status === "queued" || status === "failed") {
    return status;
  }
  return "completed";
};

export function TaskPanel({ copy, tasks, onRefresh }: { copy: AppCopy; tasks: Task[]; onRefresh: () => Promise<void> }) {
  return (
    <section className="panel task-panel" id="tasks">
      <div className="panel-header">
        <div className="panel-title">
          <ListTodo aria-hidden="true" size={20} />
          <h2>{copy.tasks.title}</h2>
        </div>
        <button className="icon-button" onClick={() => onRefresh()} type="button" title={copy.tasks.refresh} aria-label={copy.tasks.refresh}>
          <RefreshCcw aria-hidden="true" size={16} />
        </button>
      </div>
      <div className="panel-body">
        {tasks.length === 0 ? (
          <div className="empty-state">{copy.tasks.empty}</div>
        ) : (
          <ul className="list">
            {tasks.map((task) => (
              <li className="item" key={task.id}>
                <div className="trace-meta">
                  <span className="tag">{copy.tasks[statusKey(task.status)]}</span>
                  <span className="tag">{task.id}</span>
                </div>
                <h3>{task.title}</h3>
                <p>{task.summary}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
