"""Report generation — produces markdown reports from execution history and project context."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from AI.runtime.storage.history_store import HistoryStore
from AI.runtime.file_loader import FileLoader

logger = logging.getLogger("AI.Runtime.Reports")


class ReportGenerator:
    """Generates structured markdown reports from history and project data."""

    def __init__(
        self,
        history: HistoryStore,
        loader: Optional[FileLoader] = None,
    ) -> None:
        self._history = history
        self._loader = loader or FileLoader()

    # ── Individual Reports ─────────────────────────────────────────────────

    def architecture_report(self) -> str:
        """Report summarising architectural decisions and context."""
        sections: List[str] = [
            "# Architecture Report\n",
            f"*Generated: {datetime.now(timezone.utc).isoformat()}*\n",
        ]
        try:
            arch = self._loader.load_context("architecture.md")
            sections.append("## Current Architecture\n")
            sections.append(arch)
        except Exception:
            sections.append("*Architecture document not available.*\n")

        try:
            decisions = self._loader.load_context("decisions.md")
            sections.append("\n## Key Decisions\n")
            sections.append(decisions)
        except Exception:
            sections.append("*Decisions document not available.*\n")

        return "\n".join(sections)

    def sprint_report(self) -> str:
        """Markdown sprint progress report."""
        stats = self._history.get_stats()
        sections: List[str] = [
            "# Sprint Report\n",
            f"*Generated: {datetime.now(timezone.utc).isoformat()}*\n",
            "## Summary\n",
            f"- Total executions: {stats.get('total_executions', 0)}",
            f"- Average duration: {stats.get('avg_duration_ms', 0):.0f} ms",
            f"- Total tokens consumed: {stats.get('total_tokens', 0)}",
            f"- Total cost: ${stats.get('total_cost', 0):.4f}\n",
        ]

        recent = self._history.get_executions(limit=20)
        if recent:
            sections.append("## Recent Executions\n")
            sections.append("| ID | Task | Stage | Duration | Tokens |")
            sections.append("|----|------|-------|----------|--------|")
            for r in recent:
                tu = r.get("token_usage", {})
                if isinstance(tu, dict):
                    tokens = tu.get("total_tokens", "-")
                else:
                    tokens = "-"
                sections.append(
                    f"| {r['id']} | {r['task_id']} | {r['stage']} "
                    f"| {r.get('duration_ms', '-')} ms | {tokens} |"
                )

        return "\n".join(sections)

    def ai_usage_report(self) -> str:
        """Token and cost usage per provider/model."""
        all_execs = self._history.get_executions(limit=500)
        usage_by_model: Dict[str, Dict[str, Any]] = {}

        for ex in all_execs:
            model = ex.get("model", "unknown")
            tu = ex.get("token_usage", {})
            if isinstance(tu, str):
                continue
            if model not in usage_by_model:
                usage_by_model[model] = {
                    "calls": 0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "cost": 0.0,
                }
            u = usage_by_model[model]
            u["calls"] += 1
            u["prompt_tokens"] += tu.get("prompt_tokens", 0)
            u["completion_tokens"] += tu.get("completion_tokens", 0)
            u["total_tokens"] += tu.get("total_tokens", 0)
            u["cost"] += ex.get("cost", 0.0)

        lines: List[str] = [
            "# AI Usage Report\n",
            f"*Generated: {datetime.now(timezone.utc).isoformat()}*\n",
        ]
        if not usage_by_model:
            lines.append("*No usage data recorded yet.*\n")
        else:
            lines.append("| Model | Calls | Prompt Tkns | Completion Tkns | Total Tkns | Cost |")
            lines.append("|-------|-------|-------------|-----------------|------------|------|")
            for model, u in sorted(usage_by_model.items()):
                lines.append(
                    f"| {model} | {u['calls']} | {u['prompt_tokens']} "
                    f"| {u['completion_tokens']} | {u['total_tokens']} "
                    f"| ${u['cost']:.4f} |"
                )
        return "\n".join(lines)

    def task_timeline(self) -> str:
        """Chronological task execution timeline."""
        all_execs = self._history.get_executions(limit=200)
        lines: List[str] = [
            "# Task Timeline\n",
            f"*Generated: {datetime.now(timezone.utc).isoformat()}*\n",
        ]
        if not all_execs:
            lines.append("*No executions recorded yet.*\n")
        else:
            lines.append("| Timestamp | Task | Stage | Summary |")
            lines.append("|-----------|------|-------|---------|")
            for r in reversed(all_execs):
                summary = r.get("summary", "")[:80]
                lines.append(
                    f"| {r.get('timestamp', '-')} | {r['task_id']} "
                    f"| {r['stage']} | {summary} |"
                )
        return "\n".join(lines)

    def project_health(self) -> str:
        """Overall project health summary."""
        stats = self._history.get_stats()
        recent = self._history.get_executions(limit=5)

        lines: List[str] = [
            "# Project Health\n",
            f"*Generated: {datetime.now(timezone.utc).isoformat()}*\n",
            "## Key Metrics\n",
            f"- **Total pipeline executions**: {stats.get('total_executions', 0)}",
            f"- **Average stage duration**: {stats.get('avg_duration_ms', 0):.0f} ms",
            f"- **Total tokens used**: {stats.get('total_tokens', 0)}",
            f"- **Total cost**: ${stats.get('total_cost', 0):.4f}\n",
            "## Latest Activity\n",
        ]
        if recent:
            for r in recent:
                valid = "✅" if r.get("state") != "error" else "❌"
                lines.append(
                    f"- {valid} {r.get('timestamp', '-')} — "
                    f"**{r['task_id']}** / `{r['stage']}` — "
                    f"{r.get('summary', '')[:100]}"
                )
        else:
            lines.append("*No recent activity.*")
        return "\n".join(lines)

    def coverage_report(self) -> str:
        """Which files were touched per task."""
        all_execs = self._history.get_executions(limit=500)
        files_by_task: Dict[str, set] = {}

        for ex in all_execs:
            tid = ex["task_id"]
            if tid not in files_by_task:
                files_by_task[tid] = set()
            files_raw = ex.get("files", [])
            if isinstance(files_raw, list):
                files_by_task[tid].update(str(f) for f in files_raw)

        lines: List[str] = [
            "# Coverage Report\n",
            f"*Generated: {datetime.now(timezone.utc).isoformat()}*\n",
        ]
        if not files_by_task:
            lines.append("*No file data recorded yet.*\n")
        else:
            for tid in sorted(files_by_task):
                lines.append(f"## {tid}\n")
                for f in sorted(files_by_task[tid]):
                    lines.append(f"- {f}")
                lines.append("")
        return "\n".join(lines)


# ── Convenience ─────────────────────────────────────────────────────────────


def generate_report(kind: str = "health") -> str:
    """Quick-access function to generate a report by kind name.

    Args:
        kind: One of ``"architecture"``, ``"sprint"``, ``"usage"``,
              ``"timeline"``, ``"health"``, ``"coverage"``.

    Returns:
        Markdown report string.
    """
    gen = ReportGenerator(HistoryStore())
    builders = {
        "architecture": gen.architecture_report,
        "sprint": gen.sprint_report,
        "usage": gen.ai_usage_report,
        "timeline": gen.task_timeline,
        "health": gen.project_health,
        "coverage": gen.coverage_report,
    }
    builder = builders.get(kind)
    if builder is None:
        raise ValueError(f"Unknown report kind '{kind}'. Options: {list(builders)}")
    return builder()
