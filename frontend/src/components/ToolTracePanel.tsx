"use client";

import { Route } from "lucide-react";
import type { ToolTrace } from "../lib/api";
import type { AppCopy } from "../lib/i18n";

export function ToolTracePanel({ copy, traces }: { copy: AppCopy; traces: ToolTrace[] }) {
  return (
    <section className="panel trace-panel" id="traces">
      <div className="panel-header">
        <div className="panel-title">
          <Route aria-hidden="true" size={20} />
          <h2>{copy.traces.title}</h2>
        </div>
        <span className="tag">{copy.traces.count(traces.length)}</span>
      </div>
      <div className="panel-body">
        {traces.length === 0 ? (
          <div className="empty-state">{copy.traces.empty}</div>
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
