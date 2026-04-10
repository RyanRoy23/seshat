"""
SESHAT — Financial Quantification Engine
Traduit chaque gap en impact financier estimé.

Méthodologie : ALE (Annualized Loss Expectancy)
Pour chaque gap : Exposition = Probabilité × Impact

Sources des données :
- IBM Cost of a Data Breach Report 2025 : coût moyen global 4.44M$
- IBM X-Force Threat Intelligence Index 2026 : supply chain +4x en 5 ans
- WEF Global Cybersecurity Outlook 2026 : 87% voient les vulnérabilités IA
  comme le risque à la croissance la plus rapide
- EU AI Act Art. 99 : amendes jusqu'à 35M€ ou 7% du CA mondial
- Gartner : 40% des organisations auront un incident lié au shadow AI d'ici 2030

Note : ces estimations sont indicatives. Elles ne remplacent pas
une analyse de risques contextualisée (FAIR, ISO 27005).
"""

from dataclasses import dataclass
from app.core.models import (
    AgentAssessment, AIAgent, Organization, OrgSize,
    AutonomyLevel, DataSensitivity, Category,
)


# ═══════════════════════════════════════════════
# COÛTS DE RÉFÉRENCE PAR SCÉNARIO D'INCIDENT
# ═══════════════════════════════════════════════

INCIDENT_COSTS = {
    "data_exfiltration": {
        OrgSize.PME: {"low": 50_000, "mid": 250_000, "high": 1_000_000},
        OrgSize.ETI: {"low": 250_000, "mid": 1_500_000, "high": 5_000_000},
        OrgSize.GRAND_GROUPE: {"low": 1_000_000, "mid": 4_500_000, "high": 15_000_000},
        "label": "Exfiltration de données via agent IA",
        "source": "IBM Cost of a Data Breach 2025",
    },
    "malicious_code_execution": {
        OrgSize.PME: {"low": 30_000, "mid": 150_000, "high": 500_000},
        OrgSize.ETI: {"low": 150_000, "mid": 800_000, "high": 3_000_000},
        OrgSize.GRAND_GROUPE: {"low": 500_000, "mid": 3_000_000, "high": 10_000_000},
        "label": "Exécution de code malveillant par un agent",
        "source": "Estimation basée sur IBM + ANSSI",
    },
    "ai_act_fine": {
        OrgSize.PME: {"low": 100_000, "mid": 1_000_000, "high": 7_500_000},
        OrgSize.ETI: {"low": 500_000, "mid": 5_000_000, "high": 15_000_000},
        OrgSize.GRAND_GROUPE: {"low": 2_000_000, "mid": 15_000_000, "high": 35_000_000},
        "label": "Amende EU AI Act",
        "source": "EU AI Act Art. 99 — jusqu'à 35M€ ou 7% du CA",
    },
    "supply_chain_compromise": {
        OrgSize.PME: {"low": 20_000, "mid": 100_000, "high": 500_000},
        OrgSize.ETI: {"low": 200_000, "mid": 1_000_000, "high": 5_000_000},
        OrgSize.GRAND_GROUPE: {"low": 1_000_000, "mid": 5_000_000, "high": 20_000_000},
        "label": "Compromission supply chain IA (plugin, MCP, modèle)",
        "source": "IBM X-Force 2026 — supply chain attacks +4x",
    },
    "privilege_escalation": {
        OrgSize.PME: {"low": 15_000, "mid": 75_000, "high": 300_000},
        OrgSize.ETI: {"low": 100_000, "mid": 500_000, "high": 2_000_000},
        OrgSize.GRAND_GROUPE: {"low": 500_000, "mid": 2_500_000, "high": 10_000_000},
        "label": "Escalade de privilèges via identité d'agent",
        "source": "IBM X-Force 2026 — identity-based attacks vecteur n°1",
    },
    "cascading_failure": {
        OrgSize.PME: {"low": 10_000, "mid": 50_000, "high": 200_000},
        OrgSize.ETI: {"low": 100_000, "mid": 500_000, "high": 2_000_000},
        OrgSize.GRAND_GROUPE: {"low": 500_000, "mid": 2_000_000, "high": 8_000_000},
        "label": "Cascade de défaillances agents → systèmes",
        "source": "Estimation — perte d'exploitation + incident response",
    },
    "rogue_agent": {
        OrgSize.PME: {"low": 25_000, "mid": 125_000, "high": 500_000},
        OrgSize.ETI: {"low": 200_000, "mid": 1_000_000, "high": 5_000_000},
        OrgSize.GRAND_GROUPE: {"low": 1_000_000, "mid": 5_000_000, "high": 25_000_000},
        "label": "Agent rogue (actions non autorisées prolongées)",
        "source": "Estimation — impact proportionnel à la durée et aux accès",
    },
}


# ═══════════════════════════════════════════════
# MAPPING CATÉGORIE OWASP → SCÉNARIOS DE RISQUE
# ═══════════════════════════════════════════════

CATEGORY_RISK_MAP = {
    "ASI-01": [
        {"incident": "data_exfiltration", "probability_base": 0.15,
         "rationale": "Goal hijacking via prompt injection peut rediriger l'agent vers l'exfiltration de données"},
        {"incident": "malicious_code_execution", "probability_base": 0.10,
         "rationale": "Un objectif détourné peut amener l'agent à exécuter des actions destructrices"},
    ],
    "ASI-02": [
        {"incident": "malicious_code_execution", "probability_base": 0.12,
         "rationale": "Le chaînage non contrôlé d'outils peut aboutir à une exécution de code non prévue"},
        {"incident": "data_exfiltration", "probability_base": 0.10,
         "rationale": "Un outil détourné peut lire des données sensibles et les transmettre"},
    ],
    "ASI-03": [
        {"incident": "privilege_escalation", "probability_base": 0.15,
         "rationale": "L'héritage non contrôlé de credentials permet l'escalade de privilèges"},
        {"incident": "data_exfiltration", "probability_base": 0.08,
         "rationale": "Un agent avec des privilèges excessifs accède à des données hors périmètre"},
    ],
    "ASI-04": [
        {"incident": "supply_chain_compromise", "probability_base": 0.12,
         "rationale": "Un plugin ou MCP server compromis injecte du code malveillant"},
        {"incident": "malicious_code_execution", "probability_base": 0.08,
         "rationale": "Une mise à jour non vérifiée introduit une backdoor"},
    ],
    "ASI-05": [
        {"incident": "malicious_code_execution", "probability_base": 0.18,
         "rationale": "Exécution de code sans sandbox = impact direct sur le système hôte"},
    ],
    "ASI-06": [
        {"incident": "data_exfiltration", "probability_base": 0.08,
         "rationale": "La mémoire empoisonnée peut amener l'agent à exfiltrer des données sur le long terme"},
        {"incident": "rogue_agent", "probability_base": 0.06,
         "rationale": "Le memory poisoning modifie le comportement de l'agent de façon persistante"},
    ],
    "ASI-07": [
        {"incident": "data_exfiltration", "probability_base": 0.10,
         "rationale": "Des communications inter-agents non sécurisées permettent l'interception de données"},
    ],
    "ASI-08": [
        {"incident": "cascading_failure", "probability_base": 0.15,
         "rationale": "Sans circuit breaker, une défaillance d'agent se propage aux systèmes connectés"},
    ],
    "ASI-09": [
        {"incident": "data_exfiltration", "probability_base": 0.10,
         "rationale": "L'utilisateur approuve une action malveillante parce que l'agent semble fiable"},
        {"incident": "ai_act_fine", "probability_base": 0.08,
         "rationale": "L'absence de supervision humaine est une non-conformité directe EU AI Act Art. 14"},
    ],
    "ASI-10": [
        {"incident": "rogue_agent", "probability_base": 0.12,
         "rationale": "Sans monitoring, un agent rogue opère sans être détecté pendant des semaines"},
        {"incident": "data_exfiltration", "probability_base": 0.10,
         "rationale": "Un agent rogue exfiltre des données de façon continue et discrète"},
    ],
}

# EU AI Act — risque d'amende pour non-conformité
EUAI_RISK_MAP = {
    "EUAI-ART09": [
        {"incident": "ai_act_fine", "probability_base": 0.10,
         "rationale": "Absence de système de gestion des risques = non-conformité Art. 9"},
    ],
    "EUAI-ART10": [
        {"incident": "ai_act_fine", "probability_base": 0.08,
         "rationale": "Gouvernance des données insuffisante = non-conformité Art. 10"},
    ],
    "EUAI-ART11": [
        {"incident": "ai_act_fine", "probability_base": 0.08,
         "rationale": "Documentation technique absente = non-conformité Art. 11"},
    ],
    "EUAI-ART12": [
        {"incident": "ai_act_fine", "probability_base": 0.10,
         "rationale": "Absence de logging = non-conformité Art. 12 + impossibilité d'audit"},
    ],
    "EUAI-ART13": [
        {"incident": "ai_act_fine", "probability_base": 0.06,
         "rationale": "Manque de transparence = non-conformité Art. 13"},
    ],
    "EUAI-ART14": [
        {"incident": "ai_act_fine", "probability_base": 0.15,
         "rationale": "Absence de supervision humaine = non-conformité majeure Art. 14"},
    ],
    "EUAI-ART15": [
        {"incident": "ai_act_fine", "probability_base": 0.12,
         "rationale": "Résilience insuffisante aux attaques adversarielles = non-conformité Art. 15"},
        {"incident": "malicious_code_execution", "probability_base": 0.10,
         "rationale": "Vulnérabilité aux attaques adversarielles = risque d'exploitation"},
    ],
    "EUAI-ART26": [
        {"incident": "ai_act_fine", "probability_base": 0.08,
         "rationale": "Non-respect des obligations de déployeur = non-conformité Art. 26"},
    ],
}


@dataclass
class RiskExposure:
    """Exposition financière pour un gap spécifique."""
    requirement_id: str
    requirement_title: str
    category_id: str
    incident_type: str
    incident_label: str
    probability: float
    impact_low: float
    impact_mid: float
    impact_high: float
    exposure_low: float
    exposure_mid: float
    exposure_high: float
    rationale: str
    source: str


@dataclass
class FinancialReport:
    """Rapport de quantification financière."""
    agent_id: str
    agent_name: str
    total_exposure_low: float
    total_exposure_mid: float
    total_exposure_high: float
    max_ai_act_fine: float
    exposures: list[RiskExposure]
    top_risks: list[RiskExposure]
    quick_wins_value: float


class FinancialEngine:
    """
    Moteur de quantification financière SESHAT.

    Prend les gaps d'une évaluation et calcule l'exposition
    financière en euros, par agent et globalement.
    """

    def __init__(self, org: Organization):
        self.org = org

    def _adjust_probability(self, base: float, maturity: int, agent: AIAgent) -> float:
        """
        Ajuste la probabilité selon la maturité et les caractéristiques de l'agent.

        Facteurs :
        - Maturité du contrôle (0-3)
        - Niveau d'autonomie de l'agent (assisté → autonome)
        - Sensibilité des données traitées
        """
        # Ajustement par maturité
        maturity_mult = {0: 1.5, 1: 1.0, 2: 0.3, 3: 0.1}
        adjusted = base * maturity_mult.get(maturity, 1.0)

        # Ajustement par autonomie
        adjusted *= agent.autonomy.risk_multiplier

        # Ajustement par sensibilité des données
        adjusted *= (agent.data_sensitivity.risk_multiplier * 0.5 + 0.5)

        return min(adjusted, 0.95)

    def _get_costs(self, incident_type: str) -> dict:
        """Récupère les coûts pour un type d'incident selon la taille de l'org."""
        incident = INCIDENT_COSTS.get(incident_type, {})
        costs = incident.get(self.org.size, incident.get(OrgSize.ETI, {}))
        if isinstance(costs, dict) and "low" in costs:
            return {
                "low": costs["low"],
                "mid": costs["mid"],
                "high": costs["high"],
                "label": incident.get("label", incident_type),
                "source": incident.get("source", "Estimation"),
            }
        return {
            "low": 100_000, "mid": 500_000, "high": 2_000_000,
            "label": incident_type, "source": "Estimation par défaut",
        }

    def analyze_agent(self, assessment: AgentAssessment) -> FinancialReport:
        """Analyse financière complète d'un agent."""

        all_exposures = []
        total_low = 0
        total_mid = 0
        total_high = 0
        quick_wins = 0

        agent = assessment.agent

        # Analyser les catégories OWASP
        for cat in assessment.owasp_categories:
            risk_scenarios = CATEGORY_RISK_MAP.get(cat.id, [])

            for req in cat.sub_requirements:
                if not req.is_gap:
                    continue

                for scenario in risk_scenarios:
                    prob = self._adjust_probability(
                        scenario["probability_base"],
                        req.maturity_value,
                        agent,
                    )
                    costs = self._get_costs(scenario["incident"])

                    exp_low = round(prob * costs["low"])
                    exp_mid = round(prob * costs["mid"])
                    exp_high = round(prob * costs["high"])

                    exposure = RiskExposure(
                        requirement_id=req.id,
                        requirement_title=req.title,
                        category_id=cat.id,
                        incident_type=scenario["incident"],
                        incident_label=costs["label"],
                        probability=round(prob, 3),
                        impact_low=costs["low"],
                        impact_mid=costs["mid"],
                        impact_high=costs["high"],
                        exposure_low=exp_low,
                        exposure_mid=exp_mid,
                        exposure_high=exp_high,
                        rationale=scenario["rationale"],
                        source=costs["source"],
                    )
                    all_exposures.append(exposure)
                    total_low += exp_low
                    total_mid += exp_mid
                    total_high += exp_high

                    # Quick wins : gaps de niveau 1 (formaliser l'existant)
                    if req.maturity_value == 1:
                        quick_wins += exp_mid

        # Analyser les obligations EU AI Act
        for cat in assessment.euai_obligations:
            risk_scenarios = EUAI_RISK_MAP.get(cat.id, [])

            for req in cat.sub_requirements:
                if not req.is_gap:
                    continue

                for scenario in risk_scenarios:
                    prob = self._adjust_probability(
                        scenario["probability_base"],
                        req.maturity_value,
                        agent,
                    )
                    costs = self._get_costs(scenario["incident"])

                    exp_low = round(prob * costs["low"])
                    exp_mid = round(prob * costs["mid"])
                    exp_high = round(prob * costs["high"])

                    exposure = RiskExposure(
                        requirement_id=req.id,
                        requirement_title=req.title,
                        category_id=cat.id,
                        incident_type=scenario["incident"],
                        incident_label=costs["label"],
                        probability=round(prob, 3),
                        impact_low=costs["low"],
                        impact_mid=costs["mid"],
                        impact_high=costs["high"],
                        exposure_low=exp_low,
                        exposure_mid=exp_mid,
                        exposure_high=exp_high,
                        rationale=scenario["rationale"],
                        source=costs["source"],
                    )
                    all_exposures.append(exposure)
                    total_low += exp_low
                    total_mid += exp_mid
                    total_high += exp_high

                    if req.maturity_value == 1:
                        quick_wins += exp_mid

        # Trier par exposition décroissante
        all_exposures.sort(key=lambda e: e.exposure_mid, reverse=True)

        return FinancialReport(
            agent_id=agent.id,
            agent_name=agent.name,
            total_exposure_low=total_low,
            total_exposure_mid=total_mid,
            total_exposure_high=total_high,
            max_ai_act_fine=self.org.max_ai_act_fine,
            exposures=all_exposures,
            top_risks=all_exposures[:7],
            quick_wins_value=round(quick_wins),
        )

    def to_dict(self, report: FinancialReport) -> dict:
        """Exporte le rapport financier en dictionnaire."""

        def fmt(amount: float) -> str:
            if amount >= 1_000_000:
                return f"{amount/1_000_000:.1f}M €"
            elif amount >= 1_000:
                return f"{amount/1_000:.0f}K €"
            return f"{amount:.0f} €"

        return {
            "agent_id": report.agent_id,
            "agent_name": report.agent_name,
            "exposure": {
                "low": report.total_exposure_low,
                "mid": report.total_exposure_mid,
                "high": report.total_exposure_high,
                "low_formatted": fmt(report.total_exposure_low),
                "mid_formatted": fmt(report.total_exposure_mid),
                "high_formatted": fmt(report.total_exposure_high),
                "currency": "EUR",
                "period": "annuel",
            },
            "max_ai_act_fine": report.max_ai_act_fine,
            "max_ai_act_fine_formatted": fmt(report.max_ai_act_fine),
            "quick_wins_value": report.quick_wins_value,
            "quick_wins_formatted": fmt(report.quick_wins_value),
            "top_risks": [
                {
                    "requirement_id": r.requirement_id,
                    "requirement_title": r.requirement_title,
                    "incident_label": r.incident_label,
                    "probability_pct": round(r.probability * 100, 1),
                    "exposure_mid_formatted": fmt(r.exposure_mid),
                    "exposure_high_formatted": fmt(r.exposure_high),
                    "rationale": r.rationale,
                    "source": r.source,
                }
                for r in report.top_risks
            ],
            "total_exposures": len(report.exposures),
        }
