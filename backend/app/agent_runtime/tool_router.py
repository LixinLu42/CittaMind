from __future__ import annotations

from backend.app.schemas import ToolTrace


class ToolRouter:
    def trace(self, tool: str, input_summary: str, output_summary: str, *, mode: str = "mock") -> ToolTrace:
        return ToolTrace(
            tool=tool,
            status="mock" if mode == "mock" else "success",
            input_summary=input_summary,
            output_summary=output_summary,
            duration_ms=12,
            mode=mode,
        )
