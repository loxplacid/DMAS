"""Quick demo that exercises the core architecture without needing an LLM running.

Run:  python AI/runtime/demo.py
"""

import logging
import sys
from pathlib import Path

_proj_root = Path(__file__).resolve().parent.parent.parent
if str(_proj_root) not in sys.path:
    sys.path.insert(0, str(_proj_root))

from AI.runtime.schemas.response import ResponseSchema
from AI.runtime.cache.context_cache import ContextCache
from AI.runtime.file_loader import FileLoader
from AI.runtime.pipeline import Pipeline
from AI.runtime.storage.history_store import HistoryStore
from AI.runtime.reports.report_generator import ReportGenerator
from AI.runtime.validators.base import ValidatorChain, ValidationResult
from AI.runtime.validators.role_validators import (
    ArchitectValidator,
    BackendValidator,
    ReviewerValidator,
    QAValidator,
)

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)

logger = logging.getLogger("AI.Demo")


def main():
    logger.info("═══ SDMAS AI Framework — Architecture Demo ═══\n")

    # 1. Response Schema
    logger.info("1. ResponseSchema — structured JSON output")
    sample = ResponseSchema(
        summary="Designed new authentication module",
        files=["auth.py", "auth_test.py"],
        warnings=["Rate limiting not yet implemented"],
        changes=[{"file": "auth.py", "action": "create", "detail": "Login flow"}],
        confidence=0.92,
    )
    print(sample.to_json())
    print()

    # 2. Validators
    logger.info("2. Role Validators")
    arch_v = ArchitectValidator()
    backend_v = BackendValidator()
    review_v = ReviewerValidator()
    qa_v = QAValidator()

    # Mock responses
    from AI.runtime.schemas.response import AgentResponse

    good_arch = AgentResponse(schema=ResponseSchema(summary="Arch plan", files=["arch.md"]), raw="{}")
    bad_arch = AgentResponse(schema=ResponseSchema(summary="Arch plan", files=["main.py"]), raw="{}")
    good_review = AgentResponse(schema=ResponseSchema(summary="Review approved with minor feedback"), raw="{}")

    print(f"  Architect (good): valid={arch_v.validate(good_arch, {}).passed}")
    print(f"  Architect (bad):  valid={arch_v.validate(bad_arch, {}).passed}")
    print(f"  Reviewer (good):  valid={review_v.validate(good_review, {}).passed}")

    # 3. Context Cache
    logger.info("3. ContextCache — loads docs once")
    loader = FileLoader()
    cache = ContextCache(loader)
    arch = cache.get("architecture.md")
    print(f"  architecture.md: {len(arch or ''):,} chars (cached)")
    proj = cache.get("project.md")
    print(f"  project.md:      {len(proj or ''):,} chars (cached)")
    print(f"  Cache hits:      {len(cache._cache)} files\n")

    # 4. History Store
    logger.info("4. HistoryStore — SQLite execution records")
    hs = HistoryStore(":memory:")
    hs.record_execution(
        task_id="TASK-001", stage="analyze", state="pass",
        duration_ms=3400, prompt_hash="abc123", provider="lmstudio",
        model="qwen3-coder", token_usage={"total_tokens": 1200},
        files=["arch.md"], summary="Analyzed requirements",
    )
    hs.record_execution(
        task_id="TASK-001", stage="plan", state="pass",
        duration_ms=5100, prompt_hash="def456", provider="lmstudio",
        model="qwen3-coder", token_usage={"total_tokens": 2300},
        files=["plan.json"], summary="Created implementation plan",
    )
    exes = hs.get_executions()
    stats = hs.get_stats()
    print(f"  Executions:  {stats['total_executions']}")
    print(f"  Avg duration: {stats['avg_duration_ms']:.0f} ms")
    print(f"  Total tokens: {stats['total_tokens']}")
    print()

    # 5. Report Generator
    logger.info("5. ReportGenerator — markdown reports from history")
    rg = ReportGenerator(hs, loader)
    health = rg.project_health()
    print(health[:500])
    print("...\n")

    # 6. Pipeline (no LLM — just verify config loads)
    logger.info("6. Pipeline — config-driven state machine (no LLM call)")
    try:
        # Set stage to new
        loader.write_json(Path("STATE MACHINE") / "state.json", {"pipeline_stage": "new", "current_state": "IDLE"})
        # We don't run_all() because it would try to call LM Studio.
        # Instead we just verify the config loads and stages are registered.
        from AI.runtime.config import _quick_load_pipeline_stages
        stages = _quick_load_pipeline_stages()
        print(f"  Stages defined: {list(stages.keys())}")
        print(f"  Terminal stage: 'done' → next={stages['done'].get('next')}")
    except Exception as e:
        logger.warning("Pipeline verification skipped: %s", e)

    logger.info("═══ Demo complete — all systems operational ═══")


if __name__ == "__main__":
    main()
