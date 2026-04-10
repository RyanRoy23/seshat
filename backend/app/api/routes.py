"""
SESHAT — API Routes
Tous les endpoints que le frontend React appelle.

Architecture :
- Le frontend envoie des requêtes HTTP (GET, POST, PUT, DELETE)
- Le backend traite la requête, fait les calculs, et renvoie du JSON
- Le frontend affiche les données dans l'interface

Endpoints :
  GET  /api/dashboard              → Données agrégées pour la page d'accueil
  GET  /api/organization           → Profil de l'organisation
  PUT  /api/organization           → Mettre à jour le profil
  GET  /api/agents                 → Liste des agents inventoriés
  POST /api/agents                 → Ajouter un agent
  GET  /api/agents/{id}            → Détail d'un agent
  DELETE /api/agents/{id}          → Supprimer un agent
  GET  /api/frameworks/owasp       → Référentiel OWASP (questions)
  GET  /api/frameworks/euai        → Référentiel EU AI Act (questions)
  POST /api/assessments/{agent_id} → Lancer/enregistrer une évaluation
  GET  /api/assessments/{agent_id} → Résultats d'une évaluation
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

from app.core.store import store
from app.core.models import (
    AIAgent, Organization, OrgSize, AutonomyLevel,
    DataSensitivity, AIRiskLevel, MaturityLevel,
    AgentAssessment, ComplianceGrade,
    load_owasp_framework, load_euai_framework,
)
from app.core.scoring import ScoringEngine
from app.core.financial import FinancialEngine

router = APIRouter()


# ═══════════════════════════════════════════════
# PYDANTIC SCHEMAS (validation des entrées)
# ═══════════════════════════════════════════════

class OrganizationUpdate(BaseModel):
    name: str = "Mon Organisation"
    size: str = "eti"
    sector: str = "autre"
    annual_revenue: Optional[float] = None
    employee_count: Optional[int] = None
    eu_based: bool = True


class AgentCreate(BaseModel):
    id: str
    name: str
    description: str = ""
    vendor: str = ""
    agent_type: str = ""
    autonomy: str = "assisted"
    data_sensitivity: str = "internal"
    eu_risk_level: str = "minimal"
    owner: str = ""
    department: str = ""
    user_count: int = 0
    has_code_execution: bool = False
    has_internet_access: bool = False
    has_file_access: bool = False
    has_memory: bool = False
    tools: list[str] = []
    permissions: list[str] = []


class AssessmentSubmit(BaseModel):
    """Les réponses de l'utilisateur au questionnaire."""
    answers: dict[str, int] = Field(
        ...,
        description="Mapping requirement_id → maturity_level (0-3)",
        examples=[{"ASI01-R01": 2, "ASI01-R02": 1}],
    )


# ═══════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════

def _agent_to_dict(agent: AIAgent) -> dict:
    return {
        "id": agent.id,
        "name": agent.name,
        "description": agent.description,
        "vendor": agent.vendor,
        "agent_type": agent.agent_type,
        "autonomy": agent.autonomy.value,
        "autonomy_label": agent.autonomy.label,
        "data_sensitivity": agent.data_sensitivity.value,
        "data_sensitivity_label": agent.data_sensitivity.label,
        "eu_risk_level": agent.eu_risk_level.value,
        "eu_risk_level_label": agent.eu_risk_level.label,
        "eu_risk_level_color": agent.eu_risk_level.color,
        "owner": agent.owner,
        "department": agent.department,
        "user_count": agent.user_count,
        "has_code_execution": agent.has_code_execution,
        "has_internet_access": agent.has_internet_access,
        "has_file_access": agent.has_file_access,
        "has_memory": agent.has_memory,
        "tools": agent.tools,
        "permissions": agent.permissions,
        "source": agent.source,
        "has_assessment": agent.id in store.assessments,
    }


def _org_to_dict(org: Organization) -> dict:
    return {
        "name": org.name,
        "size": org.size.value,
        "size_label": org.size.label,
        "sector": org.sector,
        "annual_revenue": org.annual_revenue,
        "employee_count": org.employee_count,
        "eu_based": org.eu_based,
        "max_ai_act_fine": org.max_ai_act_fine,
    }


def _run_assessment(agent: AIAgent, answers: dict[str, int]) -> dict:
    """Exécute l'évaluation complète d'un agent."""
    import os

    data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
    owasp = load_owasp_framework(os.path.join(data_dir, "owasp_agentic_top10.json"))
    euai = load_euai_framework(os.path.join(data_dir, "eu_ai_act.json"))

    # Appliquer les réponses
    for cat in owasp:
        for req in cat.sub_requirements:
            if req.id in answers:
                value = answers[req.id]
                if 0 <= value <= 3:
                    req.maturity = MaturityLevel(value)

    for cat in euai:
        for req in cat.sub_requirements:
            if req.id in answers:
                value = answers[req.id]
                if 0 <= value <= 3:
                    req.maturity = MaturityLevel(value)

    # Créer l'évaluation
    assessment = AgentAssessment(
        agent=agent,
        owasp_categories=owasp,
        euai_obligations=euai,
    )

    # Scoring
    scoring_engine = ScoringEngine()
    score_report = scoring_engine.score_agent(assessment)
    score_dict = scoring_engine.to_dict(score_report)

    # Quantification financière
    fin_engine = FinancialEngine(store.organization)
    fin_report = fin_engine.analyze_agent(assessment)
    fin_dict = fin_engine.to_dict(fin_report)

    return {
        "agent": _agent_to_dict(agent),
        "scoring": score_dict,
        "financial": fin_dict,
        "assessed_at": datetime.utcnow().isoformat(),
        "answers": answers,
    }


# ═══════════════════════════════════════════════
# ORGANIZATION
# ═══════════════════════════════════════════════

@router.get("/organization")
def get_organization():
    """Récupère le profil de l'organisation."""
    return _org_to_dict(store.organization)


@router.put("/organization")
def update_organization(data: OrganizationUpdate):
    """Met à jour le profil de l'organisation."""
    size_map = {"pme": OrgSize.PME, "eti": OrgSize.ETI, "grand": OrgSize.GRAND_GROUPE}

    store.organization.name = data.name
    store.organization.size = size_map.get(data.size, OrgSize.ETI)
    store.organization.sector = data.sector
    store.organization.annual_revenue = data.annual_revenue
    store.organization.employee_count = data.employee_count
    store.organization.eu_based = data.eu_based

    return {"status": "updated", "organization": _org_to_dict(store.organization)}


# ═══════════════════════════════════════════════
# AGENTS
# ═══════════════════════════════════════════════

@router.get("/agents")
def list_agents():
    """Liste tous les agents IA inventoriés."""
    agents = [_agent_to_dict(a) for a in store.agents.values()]
    return {
        "total": len(agents),
        "agents": agents,
    }


@router.post("/agents")
def create_agent(data: AgentCreate):
    """Ajoute un agent à l'inventaire."""
    if data.id in store.agents:
        raise HTTPException(status_code=409, detail=f"Agent '{data.id}' existe déjà")

    autonomy_map = {
        "assisted": AutonomyLevel.ASSISTED,
        "semi_autonomous": AutonomyLevel.SEMI_AUTONOMOUS,
        "autonomous": AutonomyLevel.AUTONOMOUS,
        "fully_autonomous": AutonomyLevel.FULLY_AUTONOMOUS,
    }
    sensitivity_map = {
        "public": DataSensitivity.PUBLIC,
        "internal": DataSensitivity.INTERNAL,
        "confidential": DataSensitivity.CONFIDENTIAL,
        "personal": DataSensitivity.PERSONAL,
        "sensitive_personal": DataSensitivity.SENSITIVE_PERSONAL,
    }
    risk_map = {
        "unacceptable": AIRiskLevel.UNACCEPTABLE,
        "high": AIRiskLevel.HIGH,
        "limited": AIRiskLevel.LIMITED,
        "minimal": AIRiskLevel.MINIMAL,
    }

    agent = AIAgent(
        id=data.id,
        name=data.name,
        description=data.description,
        vendor=data.vendor,
        agent_type=data.agent_type,
        autonomy=autonomy_map.get(data.autonomy, AutonomyLevel.ASSISTED),
        data_sensitivity=sensitivity_map.get(data.data_sensitivity, DataSensitivity.INTERNAL),
        eu_risk_level=risk_map.get(data.eu_risk_level, AIRiskLevel.MINIMAL),
        owner=data.owner,
        department=data.department,
        user_count=data.user_count,
        has_code_execution=data.has_code_execution,
        has_internet_access=data.has_internet_access,
        has_file_access=data.has_file_access,
        has_memory=data.has_memory,
        tools=data.tools,
        permissions=data.permissions,
        source="manual",
    )

    store.agents[agent.id] = agent
    return {"status": "created", "agent": _agent_to_dict(agent)}


@router.get("/agents/{agent_id}")
def get_agent(agent_id: str):
    """Récupère le détail d'un agent."""
    if agent_id not in store.agents:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' non trouvé")
    return _agent_to_dict(store.agents[agent_id])


@router.delete("/agents/{agent_id}")
def delete_agent(agent_id: str):
    """Supprime un agent de l'inventaire."""
    if agent_id not in store.agents:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' non trouvé")
    del store.agents[agent_id]
    if agent_id in store.assessments:
        del store.assessments[agent_id]
    return {"status": "deleted", "agent_id": agent_id}


# ═══════════════════════════════════════════════
# FRAMEWORKS (référentiels — questions)
# ═══════════════════════════════════════════════

@router.get("/frameworks/owasp")
def get_owasp_framework():
    """Retourne le référentiel OWASP Agentic Top 10 avec toutes les questions."""
    import os, json
    filepath = os.path.join(os.path.dirname(__file__), "..", "data", "owasp_agentic_top10.json")
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/frameworks/euai")
def get_euai_framework():
    """Retourne le référentiel EU AI Act avec toutes les questions."""
    import os, json
    filepath = os.path.join(os.path.dirname(__file__), "..", "data", "eu_ai_act.json")
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


# ═══════════════════════════════════════════════
# ASSESSMENTS
# ═══════════════════════════════════════════════

@router.post("/assessments/{agent_id}")
def submit_assessment(agent_id: str, data: AssessmentSubmit):
    """
    Enregistre les réponses et calcule les scores.
    
    Le frontend envoie un dictionnaire {requirement_id: maturity_level}.
    Le backend calcule les scores OWASP, EU AI Act, la quantification
    financière, et stocke le résultat.
    """
    if agent_id not in store.agents:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' non trouvé")

    agent = store.agents[agent_id]
    result = _run_assessment(agent, data.answers)
    store.assessments[agent_id] = result

    return result


@router.get("/assessments/{agent_id}")
def get_assessment(agent_id: str):
    """Récupère les résultats d'une évaluation existante."""
    if agent_id not in store.assessments:
        raise HTTPException(
            status_code=404,
            detail=f"Aucune évaluation pour l'agent '{agent_id}'. Lancez POST /api/assessments/{agent_id}",
        )
    return store.assessments[agent_id]


# ═══════════════════════════════════════════════
# DASHBOARD
# ═══════════════════════════════════════════════

@router.get("/dashboard")
def get_dashboard():
    """
    Données agrégées pour le dashboard principal.
    
    Retourne :
    - Le profil de l'organisation
    - Le nombre d'agents inventoriés
    - Le nombre d'agents évalués
    - Le score global (moyenne des agents évalués)
    - Le grade global
    - Les gaps totaux et critiques
    - La répartition par niveau de risque EU AI Act
    - L'exposition financière globale
    - Les top 5 risques
    """
    org = store.organization
    agents = list(store.agents.values())
    assessments = store.assessments

    # Scores agrégés
    if assessments:
        scores = [a["scoring"]["scores"]["overall"] for a in assessments.values()]
        avg_score = round(sum(scores) / len(scores), 1)

        grade = ComplianceGrade.from_score(avg_score)

        total_gaps = sum(a["scoring"]["summary"]["total_gaps"] for a in assessments.values())
        critical_gaps = sum(a["scoring"]["summary"]["critical_gaps"] for a in assessments.values())

        # Exposition financière globale
        total_exposure_low = sum(a["financial"]["exposure"]["low"] for a in assessments.values())
        total_exposure_mid = sum(a["financial"]["exposure"]["mid"] for a in assessments.values())
        total_exposure_high = sum(a["financial"]["exposure"]["high"] for a in assessments.values())
        total_quick_wins = sum(a["financial"]["quick_wins_value"] for a in assessments.values())

        # OWASP spider chart data
        owasp_scores = {}
        for a in assessments.values():
            for cs in a["scoring"]["category_scores"]:
                if cs["framework"] == "owasp":
                    cat_id = cs["id"]
                    if cat_id not in owasp_scores:
                        owasp_scores[cat_id] = {"title": cs["title"], "scores": []}
                    owasp_scores[cat_id]["scores"].append(cs["score"])

        spider_data = [
            {
                "category": v["title"].split(" — ")[0] if " — " in v["title"] else v["title"],
                "category_short": k,
                "score": round(sum(v["scores"]) / len(v["scores"]), 1),
            }
            for k, v in owasp_scores.items()
        ]

        # Top 5 risques globaux
        all_risks = []
        for a in assessments.values():
            for r in a["financial"]["top_risks"]:
                r["agent_name"] = a["agent"]["name"]
                all_risks.append(r)
        all_risks.sort(key=lambda r: float(r["exposure_mid_formatted"].replace("K €", "000").replace("M €", "000000").replace(" €", "")), reverse=True)
        top_risks = all_risks[:5]

    else:
        avg_score = 0
        grade = ComplianceGrade.from_score(0)
        total_gaps = 0
        critical_gaps = 0
        total_exposure_low = 0
        total_exposure_mid = 0
        total_exposure_high = 0
        total_quick_wins = 0
        spider_data = []
        top_risks = []

    # Répartition par risque EU AI Act
    risk_distribution = {"unacceptable": 0, "high": 0, "limited": 0, "minimal": 0}
    for agent in agents:
        risk_distribution[agent.eu_risk_level.value] += 1

    def fmt(amount):
        if amount >= 1_000_000:
            return f"{amount/1_000_000:.1f}M €"
        elif amount >= 1_000:
            return f"{amount/1_000:.0f}K €"
        return f"{amount:.0f} €"

    return {
        "organization": _org_to_dict(org),
        "summary": {
            "total_agents": len(agents),
            "assessed_agents": len(assessments),
            "overall_score": avg_score,
            "grade": grade.value,
            "grade_color": grade.color,
            "total_gaps": total_gaps,
            "critical_gaps": critical_gaps,
        },
        "financial": {
            "exposure_low": total_exposure_low,
            "exposure_mid": total_exposure_mid,
            "exposure_high": total_exposure_high,
            "exposure_mid_formatted": fmt(total_exposure_mid),
            "quick_wins_value": total_quick_wins,
            "quick_wins_formatted": fmt(total_quick_wins),
            "max_ai_act_fine": org.max_ai_act_fine,
            "max_ai_act_fine_formatted": fmt(org.max_ai_act_fine),
        },
        "risk_distribution": risk_distribution,
        "spider_data": spider_data,
        "top_risks": top_risks,
        "agents": [_agent_to_dict(a) for a in agents],
    }


# ═══════════════════════════════════════════════
# ENTRA ID SCAN
# ═══════════════════════════════════════════════

class EntraScanRequest(BaseModel):
    """Paramètres pour scanner un tenant Entra ID."""
    tenant_id: str = ""
    client_id: str = ""
    client_secret: str = ""
    demo_mode: bool = True


@router.post("/inventory/scan-entra")
def scan_entra(data: EntraScanRequest):
    """
    Scanne le tenant Entra ID pour détecter les agents IA.

    En mode démo (demo_mode=true) : utilise des données simulées.
    En mode réel : se connecte à Microsoft Graph API avec les credentials.

    Les agents détectés sont automatiquement ajoutés à l'inventaire.
    Si un agent avec le même entra_app_id existe déjà, il est mis à jour.
    """
    from app.connectors.entra_connector import EntraConnector

    if data.demo_mode:
        connector = EntraConnector.demo()
    else:
        if not all([data.tenant_id, data.client_id, data.client_secret]):
            raise HTTPException(
                status_code=400,
                detail="tenant_id, client_id et client_secret sont requis en mode réel",
            )
        connector = EntraConnector(data.tenant_id, data.client_id, data.client_secret)

    try:
        result = connector.scan()
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Erreur de connexion à Microsoft Graph : {str(e)}",
        )

    # Ajouter les agents détectés à l'inventaire
    added = 0
    updated = 0
    for agent in result.agents_created:
        # Vérifier si l'agent existe déjà (par entra_app_id)
        existing = None
        for existing_agent in store.agents.values():
            if existing_agent.entra_app_id == agent.entra_app_id:
                existing = existing_agent
                break

        if existing:
            # Mettre à jour les informations
            existing.permissions = agent.permissions
            existing.user_count = agent.user_count
            existing.data_sensitivity = agent.data_sensitivity
            updated += 1
        else:
            store.agents[agent.id] = agent
            added += 1

    scan_dict = connector.to_dict(result)
    scan_dict["inventory_impact"] = {
        "agents_added": added,
        "agents_updated": updated,
        "total_agents": len(store.agents),
    }

    return scan_dict
