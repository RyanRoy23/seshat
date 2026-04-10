"""
SESHAT — Core Data Models
Modèles de données pour l'inventaire des agents IA,
l'évaluation des risques et la quantification financière.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from datetime import datetime


# ═══════════════════════════════════════════════
# ENUMS
# ═══════════════════════════════════════════════

class MaturityLevel(Enum):
    """Niveau de maturité d'un contrôle (0-3)."""
    NOT_IMPLEMENTED = 0
    INITIAL = 1
    DEFINED = 2
    MANAGED = 3

    @property
    def label(self) -> str:
        return {
            0: "Non implémenté",
            1: "Initial / Partiel",
            2: "Défini / Implémenté",
            3: "Géré / Mesuré",
        }[self.value]

    @property
    def is_gap(self) -> bool:
        return self.value <= 1


class AIRiskLevel(Enum):
    """Classification de risque EU AI Act."""
    UNACCEPTABLE = "unacceptable"
    HIGH = "high"
    LIMITED = "limited"
    MINIMAL = "minimal"

    @property
    def label(self) -> str:
        return {
            "unacceptable": "Risque inacceptable",
            "high": "Haut risque",
            "limited": "Risque limité",
            "minimal": "Risque minimal",
        }[self.value]

    @property
    def color(self) -> str:
        return {
            "unacceptable": "#DC2626",
            "high": "#EF4444",
            "limited": "#F59E0B",
            "minimal": "#10B981",
        }[self.value]


class AutonomyLevel(Enum):
    """Niveau d'autonomie d'un agent IA."""
    ASSISTED = "assisted"
    SEMI_AUTONOMOUS = "semi_autonomous"
    AUTONOMOUS = "autonomous"
    FULLY_AUTONOMOUS = "fully_autonomous"

    @property
    def label(self) -> str:
        return {
            "assisted": "Assisté (humain décide, IA propose)",
            "semi_autonomous": "Semi-autonome (IA agit, humain valide)",
            "autonomous": "Autonome (IA agit, humain supervise)",
            "fully_autonomous": "Entièrement autonome (IA agit sans supervision)",
        }[self.value]

    @property
    def risk_multiplier(self) -> float:
        return {
            "assisted": 0.5,
            "semi_autonomous": 1.0,
            "autonomous": 1.5,
            "fully_autonomous": 2.0,
        }[self.value]


class DataSensitivity(Enum):
    """Sensibilité des données traitées par l'agent."""
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    PERSONAL = "personal"
    SENSITIVE_PERSONAL = "sensitive_personal"

    @property
    def label(self) -> str:
        return {
            "public": "Données publiques",
            "internal": "Données internes",
            "confidential": "Données confidentielles",
            "personal": "Données personnelles (RGPD)",
            "sensitive_personal": "Données sensibles (santé, biométrie, opinions)",
        }[self.value]

    @property
    def risk_multiplier(self) -> float:
        return {
            "public": 0.5,
            "internal": 1.0,
            "confidential": 1.5,
            "personal": 2.0,
            "sensitive_personal": 3.0,
        }[self.value]


class OrgSize(Enum):
    PME = "pme"
    ETI = "eti"
    GRAND_GROUPE = "grand"

    @property
    def label(self) -> str:
        return {
            "pme": "PME (50-250 salariés)",
            "eti": "ETI (250-5000 salariés)",
            "grand": "Grand groupe (5000+ salariés)",
        }[self.value]


class ComplianceGrade(Enum):
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    F = "F"

    @property
    def color(self) -> str:
        return {
            "A": "#10B981", "B": "#3B82F6", "C": "#E5A100",
            "D": "#EF4444", "F": "#DC2626",
        }[self.value]

    @classmethod
    def from_score(cls, score: float) -> "ComplianceGrade":
        if score >= 80:
            return cls.A
        elif score >= 60:
            return cls.B
        elif score >= 40:
            return cls.C
        elif score >= 20:
            return cls.D
        else:
            return cls.F


# ═══════════════════════════════════════════════
# AGENT INVENTORY
# ═══════════════════════════════════════════════

@dataclass
class AIAgent:
    """
    Un agent IA inventorié dans l'organisation.
    C'est l'unité de base de SESHAT — chaque agent est évalué
    individuellement sur les risques OWASP et le EU AI Act.
    """
    id: str
    name: str
    description: str = ""
    vendor: str = ""
    agent_type: str = ""              # copilot, chatbot, autonomous, coding_assistant
    autonomy: AutonomyLevel = AutonomyLevel.ASSISTED
    data_sensitivity: DataSensitivity = DataSensitivity.INTERNAL
    eu_risk_level: AIRiskLevel = AIRiskLevel.MINIMAL
    owner: str = ""                    # Responsable métier
    department: str = ""
    user_count: int = 0
    has_code_execution: bool = False
    has_internet_access: bool = False
    has_file_access: bool = False
    has_memory: bool = False           # Mémoire persistante inter-sessions
    tools: list[str] = field(default_factory=list)  # Outils/APIs accessibles
    mcp_servers: list[str] = field(default_factory=list)
    permissions: list[str] = field(default_factory=list)  # OAuth permissions
    source: str = "manual"             # manual | entra_id | api
    entra_app_id: Optional[str] = None  # App registration ID si détecté via Entra
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())


# ═══════════════════════════════════════════════
# ASSESSMENT
# ═══════════════════════════════════════════════

@dataclass
class SubRequirement:
    """Une sous-exigence du référentiel (OWASP ou EU AI Act)."""
    id: str
    title: str
    question: str
    guidance: str
    maturity_levels: dict[str, str]
    maturity: Optional[MaturityLevel] = None
    notes: str = ""
    evidence: str = ""

    @property
    def is_gap(self) -> bool:
        if self.maturity is None:
            return True
        return self.maturity.is_gap

    @property
    def maturity_value(self) -> int:
        return self.maturity.value if self.maturity else 0


@dataclass
class Category:
    """
    Une catégorie du référentiel.
    OWASP : ASI-01 à ASI-10
    EU AI Act : Article 9 à Article 26
    """
    id: str
    title: str
    description: str
    weight: float
    sub_requirements: list[SubRequirement]
    framework: str = "owasp"  # owasp | eu_ai_act

    @property
    def score(self) -> float:
        evaluated = [r for r in self.sub_requirements if r.maturity is not None]
        if not evaluated:
            return 0.0
        max_score = len(evaluated) * 3
        actual = sum(r.maturity_value for r in evaluated)
        return round((actual / max_score) * 100, 1) if max_score > 0 else 0.0

    @property
    def gap_count(self) -> int:
        return sum(1 for r in self.sub_requirements if r.is_gap)

    @property
    def critical_gap_count(self) -> int:
        return sum(1 for r in self.sub_requirements
                   if r.maturity is not None and r.maturity.value == 0)


@dataclass
class AgentAssessment:
    """
    Évaluation complète d'un agent IA.
    Combine les scores OWASP et EU AI Act.
    """
    agent: AIAgent
    owasp_categories: list[Category]
    euai_obligations: list[Category]
    assessed_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    @property
    def owasp_score(self) -> float:
        total_weight = sum(c.weight for c in self.owasp_categories)
        weighted = sum(c.score * c.weight for c in self.owasp_categories)
        return round(weighted / total_weight, 1) if total_weight > 0 else 0.0

    @property
    def euai_score(self) -> float:
        if not self.euai_obligations:
            return 0.0
        return round(sum(c.score for c in self.euai_obligations) / len(self.euai_obligations), 1)

    @property
    def overall_score(self) -> float:
        # OWASP pèse 60%, EU AI Act 40%
        return round(self.owasp_score * 0.6 + self.euai_score * 0.4, 1)

    @property
    def grade(self) -> ComplianceGrade:
        return ComplianceGrade.from_score(self.overall_score)

    @property
    def total_gaps(self) -> int:
        owasp_gaps = sum(c.gap_count for c in self.owasp_categories)
        euai_gaps = sum(c.gap_count for c in self.euai_obligations)
        return owasp_gaps + euai_gaps

    @property
    def critical_gaps(self) -> int:
        owasp = sum(c.critical_gap_count for c in self.owasp_categories)
        euai = sum(c.critical_gap_count for c in self.euai_obligations)
        return owasp + euai


# ═══════════════════════════════════════════════
# ORGANIZATION
# ═══════════════════════════════════════════════

@dataclass
class Organization:
    """Profil de l'organisation évaluée."""
    name: str = "Mon Organisation"
    size: OrgSize = OrgSize.ETI
    sector: str = "autre"
    annual_revenue: Optional[float] = None
    employee_count: Optional[int] = None
    eu_based: bool = True

    @property
    def max_ai_act_fine(self) -> float:
        """Amende maximale EU AI Act applicable."""
        base = 35_000_000
        pct = 0.07
        if self.annual_revenue:
            return max(base, self.annual_revenue * pct)
        return base


@dataclass
class OrganizationAssessment:
    """
    Évaluation globale de l'organisation.
    Agrège les évaluations individuelles de tous les agents.
    """
    organization: Organization
    agents: list[AIAgent]
    assessments: list[AgentAssessment]
    assessed_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    @property
    def overall_score(self) -> float:
        if not self.assessments:
            return 0.0
        return round(sum(a.overall_score for a in self.assessments) / len(self.assessments), 1)

    @property
    def grade(self) -> ComplianceGrade:
        return ComplianceGrade.from_score(self.overall_score)

    @property
    def total_agents(self) -> int:
        return len(self.agents)

    @property
    def high_risk_agents(self) -> int:
        return sum(1 for a in self.agents
                   if a.eu_risk_level in (AIRiskLevel.HIGH, AIRiskLevel.UNACCEPTABLE))

    @property
    def total_gaps(self) -> int:
        return sum(a.total_gaps for a in self.assessments)

    @property
    def critical_gaps(self) -> int:
        return sum(a.critical_gaps for a in self.assessments)

    @property
    def agents_by_risk_level(self) -> dict[str, int]:
        result = {"unacceptable": 0, "high": 0, "limited": 0, "minimal": 0}
        for agent in self.agents:
            result[agent.eu_risk_level.value] += 1
        return result


# ═══════════════════════════════════════════════
# FRAMEWORK LOADER
# ═══════════════════════════════════════════════

def load_owasp_framework(filepath: str = None) -> list[Category]:
    """Charge le référentiel OWASP Agentic Top 10 depuis le JSON."""
    import json
    import os

    if filepath is None:
        filepath = os.path.join(
            os.path.dirname(__file__), "..", "data", "owasp_agentic_top10.json"
        )

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    categories = []
    for cat in data["categories"]:
        sub_reqs = []
        for sr in cat["sub_requirements"]:
            sub_reqs.append(SubRequirement(
                id=sr["id"],
                title=sr["title"],
                question=sr["question"],
                guidance=sr["guidance"],
                maturity_levels=sr["maturity_levels"],
            ))
        categories.append(Category(
            id=cat["id"],
            title=cat["title"],
            description=cat["description"],
            weight=cat["weight"],
            sub_requirements=sub_reqs,
            framework="owasp",
        ))

    return categories


def load_euai_framework(filepath: str = None) -> list[Category]:
    """Charge le référentiel EU AI Act depuis le JSON."""
    import json
    import os

    if filepath is None:
        filepath = os.path.join(
            os.path.dirname(__file__), "..", "data", "eu_ai_act.json"
        )

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    categories = []
    for obligation in data["obligations"]:
        sub_reqs = []
        for sr in obligation["sub_requirements"]:
            sub_reqs.append(SubRequirement(
                id=sr["id"],
                title=sr["title"],
                question=sr["question"],
                guidance=sr["guidance"],
                maturity_levels=sr["maturity_levels"],
            ))
        categories.append(Category(
            id=obligation["id"],
            title=f"{obligation['article']} — {obligation['title']}",
            description=obligation["description"],
            weight=1.0,
            sub_requirements=sub_reqs,
            framework="eu_ai_act",
        ))

    return categories
