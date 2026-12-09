"""
Initial scoring-rubric configuration structure for future Phase 2 (Skill Gap Analyzer)
and Phase 8 (Opportunity Matcher). Defined in Phase 1 as a foundation task.
"""
from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class RubricWeightConfig:
    self_reported_weight: float = 0.25
    project_evidence_weight: float = 0.35
    assessed_evidence_weight: float = 0.40


DEFAULT_RUBRIC_CONFIG: Dict[str, RubricWeightConfig] = {
    "phase_2_skill_gap": RubricWeightConfig(),
    "phase_8_opportunity_match": RubricWeightConfig(
        self_reported_weight=0.15,
        project_evidence_weight=0.40,
        assessed_evidence_weight=0.45,
    ),
}
