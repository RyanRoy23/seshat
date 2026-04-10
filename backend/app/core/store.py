"""
SESHAT — Data Store
Stockage en mémoire pour la v1.
Remplaçable par SQLite ou PostgreSQL en v2 sans changer l'API.

Pourquoi en mémoire pour la v1 ?
Parce qu'ajouter une base de données maintenant ajouterait
de la complexité sans valeur immédiate. L'objectif de la v1
est de démontrer le concept, pas de gérer la persistance.
Les données sont recréées à chaque redémarrage.
"""

from app.core.models import (
    AIAgent, Organization, OrgSize, AutonomyLevel,
    DataSensitivity, AIRiskLevel,
)


class DataStore:
    """Stockage en mémoire thread-safe (suffisant pour la v1 mono-utilisateur)."""

    def __init__(self):
        self.organization = Organization(
            name="Mon Organisation",
            size=OrgSize.ETI,
            sector="autre",
        )
        self.agents: dict[str, AIAgent] = {}
        self.assessments: dict[str, dict] = {}  # agent_id → assessment results
        self._load_demo_agents()

    def _load_demo_agents(self):
        """Charge des agents de démonstration pour tester immédiatement."""
        demo_agents = [
            AIAgent(
                id="copilot-m365",
                name="Microsoft Copilot M365",
                description="Assistant IA intégré à Microsoft 365 (Word, Excel, Outlook, Teams)",
                vendor="Microsoft",
                agent_type="copilot",
                autonomy=AutonomyLevel.SEMI_AUTONOMOUS,
                data_sensitivity=DataSensitivity.CONFIDENTIAL,
                eu_risk_level=AIRiskLevel.LIMITED,
                owner="DSI",
                department="Toute l'organisation",
                user_count=500,
                has_internet_access=True,
                has_file_access=True,
                has_memory=True,
                tools=["email_draft", "document_summary", "data_analysis", "meeting_notes"],
                permissions=["Mail.Read", "Files.ReadWrite", "Chat.ReadWrite", "Calendar.Read"],
                source="manual",
            ),
            AIAgent(
                id="chatgpt-enterprise",
                name="ChatGPT Enterprise",
                description="Plateforme conversationnelle IA pour usage professionnel",
                vendor="OpenAI",
                agent_type="chatbot",
                autonomy=AutonomyLevel.ASSISTED,
                data_sensitivity=DataSensitivity.INTERNAL,
                eu_risk_level=AIRiskLevel.MINIMAL,
                owner="Direction Innovation",
                department="R&D, Marketing, RH",
                user_count=150,
                has_internet_access=True,
                has_file_access=True,
                has_memory=True,
                tools=["web_browsing", "code_interpreter", "file_upload"],
                permissions=[],
                source="manual",
            ),
            AIAgent(
                id="github-copilot",
                name="GitHub Copilot",
                description="Assistant de développement IA intégré aux IDE",
                vendor="GitHub / Microsoft",
                agent_type="coding_assistant",
                autonomy=AutonomyLevel.SEMI_AUTONOMOUS,
                data_sensitivity=DataSensitivity.CONFIDENTIAL,
                eu_risk_level=AIRiskLevel.LIMITED,
                owner="Direction Technique",
                department="Développement",
                user_count=30,
                has_code_execution=True,
                has_file_access=True,
                has_internet_access=True,
                tools=["code_generation", "code_review", "test_generation", "cli_commands"],
                permissions=["repo:read", "repo:write"],
                source="manual",
            ),
        ]

        for agent in demo_agents:
            self.agents[agent.id] = agent


# Instance globale — partagée entre toutes les routes
store = DataStore()
