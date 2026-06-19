"use client";

import { RefreshCcw, ListTodo } from "lucide-react";
import type { Task } from "../lib/api";

export function TaskPanel({ tasks, onRefresh }: { tasks: Task[]; onRefresh: () => Promise<void> }) {
  return (
    <section className="panel task-panel">
      <div className="panel-header">
        <div className="panel-title">
          <ListTodo aria-hidden="true" size={20} />
          <h2>Task Panel</h2>
        </div>
        <button className="icon-button" onClick={() => onRefresh()} type="button" title="Refresh tasks" aria-label="Refresh tasks">
          <RefreshCcw aria-hidden="true" size={16} />
        </button>
      </div>
      <div className="panel-body">
        {tasks.length === 0 ? (
          <div className="empty-state">No tasks yet.</div>
        ) : (
          <ul className="list">
            {tasks.map((task) => (
              <li className="item" key={task.id}>
                <div className="trace-meta">
                  <span className="tag">{task.status}</span>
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
