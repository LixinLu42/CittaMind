"use client";

import { Route } from "lucide-react";
import type { ToolTrace } from "../lib/api";

export function ToolTracePanel({ traces }: { traces: ToolTrace[] }) {
  return (
    <section className="panel trace-panel">
      <div className="panel-header">
        <div className="panel-title">
          <Route aria-hidden="true" size={20} />
          <h2>Tool Trace Panel</h2>
        </div>
        <span className="tag">{traces.length} traces</span>
      </div>
      <div className="panel-body">
        {traces.length === 0 ? (
          <div className="empty-state">Run chat or a capability to inspect tool traces.</div>
        ) : (
          <ul className="list">
            {traces.map((trace) => (
              <li className="item trace-row" key={trace.id}>
                <div className="trace-meta">
                  <span className="tag">{trace.tool}</span>
                  <span className="tag">{trace.status}</span>
                  <span className="tag">{trace.duration_ms} ms</span>
                </div>
                <h3>{trace.input_summary}</h3>
                <p>{trace.output_summary}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
