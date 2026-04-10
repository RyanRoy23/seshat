"""
SESHAT — Scoring Engine
Calcule les scores pondérés, identifie les gaps,
et génère le plan de remédiation priorisé.

Méthodologie :
- Chaque sous-exigence est notée de 0 à 3
- Le score d'une catégorie = (somme des notes / score max) × 100
- Le score global OWASP = moyenne pondérée par les poids des catégories
- Le score global EU AI Act = moyenne simple des obligations
- Le score global SESHAT = OWASP (60%) + EU AI Act (40%)

Pourquoi 60/40 ?
L'OWASP Agentic Top 10 couvre les risques techniques opérationnels —
c'est ce qui protège l'organisation au quotidien.
Le EU AI Act couvre la conformité réglementaire —
c'est ce qui évite les amendes.
Les deux sont essentiels, mais les risques techniques
ont un impact plus immédiat.
"""

from dataclasses import dataclass, field
from app.core.models import (
    AgentAssessment, OrganizationAssessment, Category,
    SubRequirement, ComplianceGrade, MaturityLevel,
)


@dataclass
class GapDetail:
    """Détail d'un gap identifié."""
    requirement_id: str
    requirement_title: str
    category_id: str
    category_title: str
    framework: str              # owasp | eu_ai_act
    current_maturity: int
    current_label: str
    target_maturity: int        # Toujours 2 minimum
    question: str
    guidance: str
    priority: str               # critical | high | medium | low
    effort: str                 # quick_win | short_term | medium_term | long_term
    effort_label: str


@dataclass
class CategoryScore:
    """Score détaillé d'une catégorie."""
    category_id: str
    category_title: str
    framework: str
    score: float
    weight: float
    weighted_score: float
    total_requirements: int
    gaps: int
    critical_gaps: int


@dataclass
class ScoringReport:
    """Rapport de scoring complet pour un agent."""
    agent_id: str
    agent_name: str
    owasp_score: float
    euai_score: float
    overall_score: float
    grade: str
    grade_color: str
    category_scores: list[CategoryScore]
    gaps: list[GapDetail]
    total_gaps: int
    critical_gaps: int
    remediation_plan: dict      # Par phase : immediate, short, medium, long


class ScoringEngine:
    """
    Moteur de scoring SESHAT.

    Usage :
        engine = ScoringEngine()
        report = engine.score_agent(assessment)
        org_report = engine.score_organization(org_assessment)
    """

    def _classify_priority(self, maturity: int, weight: float) -> str:
        """
        Détermine la priorité d'un gap.

        Logique :
        - Maturity 0 + poids >= 1.3 = critique (contrôle absent sur un risque majeur)
        - Maturity 0 + poids < 1.3 = élevé
        - Maturity 1 + poids >= 1.3 = élevé
        - Maturity 1 + poids < 1.3 = moyen
        """
        if maturity == 0:
            return "critical" if weight >= 1.3 else "high"
        elif maturity == 1:
            return "high" if weight >= 1.3 else "medium"
        return "low"

    def _classify_effort(self, requirement_id: str, maturity: int) -> tuple[str, str]:
        """
        Estime l'effort de remédiation.

        Logique simplifiée :
        - Passer de 0 à 2 = effort moyen à long terme (implémenter from scratch)
        - Passer de 1 à 2 = effort court terme (formaliser l'existant)
        - Les contrôles d'identité/accès = effort moyen (configuration)
        - Les contrôles organisationnels = effort long (processus, formation)
        """
        if maturity == 0:
            if "R01" in requirement_id:
                return "medium_term", "Moyen terme (1-3 mois)"
            return "long_term", "Long terme (> 3 mois)"
        elif maturity == 1:
            return "short_term", "Court terme (< 1 mois)"
        return "quick_win", "Quick win (< 2 semaines)"

    def score_agent(self, assessment: AgentAssessment) -> ScoringReport:
        """Calcule le scoring complet d'un agent."""

        category_scores = []
        all_gaps = []

        # Score OWASP
        for cat in assessment.owasp_categories:
            cs = CategoryScore(
                category_id=cat.id,
                category_title=cat.title,
                framework="owasp",
                score=cat.score,
                weight=cat.weight,
                weighted_score=round(cat.score * cat.weight, 1),
                total_requirements=len(cat.sub_requirements),
                gaps=cat.gap_count,
                critical_gaps=cat.critical_gap_count,
            )
            category_scores.append(cs)

            # Identifier les gaps
            for req in cat.sub_requirements:
                if req.is_gap:
                    priority = self._classify_priority(req.maturity_value, cat.weight)
                    effort, effort_label = self._classify_effort(req.id, req.maturity_value)

                    gap = GapDetail(
                        requirement_id=req.id,
                        requirement_title=req.title,
                        category_id=cat.id,
                        category_title=cat.title,
                        framework="owasp",
                        current_maturity=req.maturity_value,
                        current_label=req.maturity.label if req.maturity else "Non évalué",
                        target_maturity=2,
                        question=req.question,
                        guidance=req.guidance,
                        priority=priority,
                        effort=effort,
                        effort_label=effort_label,
                    )
                    all_gaps.append(gap)

        # Score EU AI Act
        for cat in assessment.euai_obligations:
            cs = CategoryScore(
                category_id=cat.id,
                category_title=cat.title,
                framework="eu_ai_act",
                score=cat.score,
                weight=cat.weight,
                weighted_score=round(cat.score * cat.weight, 1),
                total_requirements=len(cat.sub_requirements),
                gaps=cat.gap_count,
                critical_gaps=cat.critical_gap_count,
            )
            category_scores.append(cs)

            for req in cat.sub_requirements:
                if req.is_gap:
                    priority = self._classify_priority(req.maturity_value, 1.3)
                    effort, effort_label = self._classify_effort(req.id, req.maturity_value)

                    gap = GapDetail(
                        requirement_id=req.id,
                        requirement_title=req.title,
                        category_id=cat.id,
                        category_title=cat.title,
                        framework="eu_ai_act",
                        current_maturity=req.maturity_value,
                        current_label=req.maturity.label if req.maturity else "Non évalué",
                        target_maturity=2,
                        question=req.question,
                        guidance=req.guidance,
                        priority=priority,
                        effort=effort,
                        effort_label=effort_label,
                    )
                    all_gaps.append(gap)

        # Trier les gaps par priorité
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        all_gaps.sort(key=lambda g: priority_order.get(g.priority, 99))

        # Plan de remédiation
        plan = {
            "immediate": sum(1 for g in all_gaps if g.priority == "critical"),
            "short_term": sum(1 for g in all_gaps if g.effort == "short_term"),
            "medium_term": sum(1 for g in all_gaps if g.effort == "medium_term"),
            "long_term": sum(1 for g in all_gaps if g.effort == "long_term"),
        }

        grade = assessment.grade

        return ScoringReport(
            agent_id=assessment.agent.id,
            agent_name=assessment.agent.name,
            owasp_score=assessment.owasp_score,
            euai_score=assessment.euai_score,
            overall_score=assessment.overall_score,
            grade=grade.value,
            grade_color=grade.color,
            category_scores=category_scores,
            gaps=all_gaps,
            total_gaps=len(all_gaps),
            critical_gaps=sum(1 for g in all_gaps if g.priority == "critical"),
            remediation_plan=plan,
        )

    def to_dict(self, report: ScoringReport) -> dict:
        """Exporte le rapport en dictionnaire pour l'API JSON."""
        return {
            "agent_id": report.agent_id,
            "agent_name": report.agent_name,
            "scores": {
                "owasp": report.owasp_score,
                "eu_ai_act": report.euai_score,
                "overall": report.overall_score,
                "grade": report.grade,
                "grade_color": report.grade_color,
            },
            "category_scores": [
                {
                    "id": cs.category_id,
                    "title": cs.category_title,
                    "framework": cs.framework,
                    "score": cs.score,
                    "weight": cs.weight,
                    "weighted_score": cs.weighted_score,
                    "total_requirements": cs.total_requirements,
                    "gaps": cs.gaps,
                    "critical_gaps": cs.critical_gaps,
                }
                for cs in report.category_scores
            ],
            "gaps": [
                {
                    "id": g.requirement_id,
                    "title": g.requirement_title,
                    "category": g.category_title,
                    "framework": g.framework,
                    "current_maturity": g.current_maturity,
                    "current_label": g.current_label,
                    "target_maturity": g.target_maturity,
                    "priority": g.priority,
                    "effort": g.effort,
                    "effort_label": g.effort_label,
                    "guidance": g.guidance,
                }
                for g in report.gaps
            ],
            "summary": {
                "total_gaps": report.total_gaps,
                "critical_gaps": report.critical_gaps,
                "remediation_plan": report.remediation_plan,
            },
        }
