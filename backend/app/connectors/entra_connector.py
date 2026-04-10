"""
SESHAT — Entra ID Connector
Détecte les applications IA déployées dans un tenant Azure/Entra ID
via l'API Microsoft Graph.

Comment ça marche :
1. On s'authentifie auprès d'Entra ID avec un client_id/client_secret
2. On interroge l'API Graph pour récupérer les service principals (applications)
3. On filtre celles qui correspondent à des applications IA connues
4. Pour chaque application détectée, on récupère ses permissions OAuth
5. On traduit le tout en objets AIAgent pour l'inventaire SESHAT

Endpoints Microsoft Graph utilisés :
- GET /servicePrincipals → liste des applications dans le tenant
- GET /servicePrincipals/{id}/appRoleAssignments → permissions d'une app
- GET /servicePrincipals/{id}/oauth2PermissionGrants → permissions déléguées

Prérequis :
- Une app registration dans Entra ID avec les permissions :
  Application.Read.All, Directory.Read.All
- Un client_id et client_secret
- Le tenant_id de l'organisation

C'est le même setup que le CloudSec Audit Toolkit.
"""

import json
import os
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

from app.core.models import (
    AIAgent, AutonomyLevel, DataSensitivity, AIRiskLevel,
)


# ═══════════════════════════════════════════════
# BASE DE CONNAISSANCES DES APPLICATIONS IA
# ═══════════════════════════════════════════════
#
# Quand on scanne un tenant Entra ID, on cherche des
# service principals dont le nom ou l'app_id correspond
# à des applications IA connues. Cette base de connaissances
# permet de les identifier et de les classifier automatiquement.

KNOWN_AI_APPS = {
    # Microsoft Copilot ecosystem
    "Microsoft 365 Copilot": {
        "vendor": "Microsoft",
        "agent_type": "copilot",
        "autonomy": AutonomyLevel.SEMI_AUTONOMOUS,
        "data_sensitivity": DataSensitivity.CONFIDENTIAL,
        "eu_risk_level": AIRiskLevel.LIMITED,
        "description": "Assistant IA intégré à Microsoft 365",
        "keywords": ["copilot", "m365 copilot", "microsoft 365 copilot"],
    },
    "Microsoft Copilot Studio": {
        "vendor": "Microsoft",
        "agent_type": "agent_builder",
        "autonomy": AutonomyLevel.AUTONOMOUS,
        "data_sensitivity": DataSensitivity.CONFIDENTIAL,
        "eu_risk_level": AIRiskLevel.HIGH,
        "description": "Plateforme de création d'agents IA custom",
        "keywords": ["copilot studio", "power virtual agents"],
    },
    "GitHub Copilot": {
        "vendor": "GitHub / Microsoft",
        "agent_type": "coding_assistant",
        "autonomy": AutonomyLevel.SEMI_AUTONOMOUS,
        "data_sensitivity": DataSensitivity.CONFIDENTIAL,
        "eu_risk_level": AIRiskLevel.LIMITED,
        "description": "Assistant de développement IA dans les IDE",
        "keywords": ["github copilot", "copilot for business"],
    },
    # OpenAI
    "ChatGPT Enterprise": {
        "vendor": "OpenAI",
        "agent_type": "chatbot",
        "autonomy": AutonomyLevel.ASSISTED,
        "data_sensitivity": DataSensitivity.INTERNAL,
        "eu_risk_level": AIRiskLevel.MINIMAL,
        "description": "Plateforme conversationnelle IA professionnelle",
        "keywords": ["chatgpt", "openai", "chat gpt"],
    },
    # Google
    "Google Gemini": {
        "vendor": "Google",
        "agent_type": "chatbot",
        "autonomy": AutonomyLevel.ASSISTED,
        "data_sensitivity": DataSensitivity.INTERNAL,
        "eu_risk_level": AIRiskLevel.MINIMAL,
        "description": "Assistant IA Google",
        "keywords": ["gemini", "google ai", "bard"],
    },
    # Anthropic
    "Claude": {
        "vendor": "Anthropic",
        "agent_type": "chatbot",
        "autonomy": AutonomyLevel.ASSISTED,
        "data_sensitivity": DataSensitivity.INTERNAL,
        "eu_risk_level": AIRiskLevel.MINIMAL,
        "description": "Assistant IA Anthropic",
        "keywords": ["claude", "anthropic"],
    },
    # Salesforce
    "Salesforce Einstein": {
        "vendor": "Salesforce",
        "agent_type": "copilot",
        "autonomy": AutonomyLevel.SEMI_AUTONOMOUS,
        "data_sensitivity": DataSensitivity.PERSONAL,
        "eu_risk_level": AIRiskLevel.LIMITED,
        "description": "IA intégrée à Salesforce CRM",
        "keywords": ["einstein", "salesforce ai", "agentforce"],
    },
    # ServiceNow
    "ServiceNow Now Assist": {
        "vendor": "ServiceNow",
        "agent_type": "copilot",
        "autonomy": AutonomyLevel.SEMI_AUTONOMOUS,
        "data_sensitivity": DataSensitivity.INTERNAL,
        "eu_risk_level": AIRiskLevel.LIMITED,
        "description": "IA intégrée à ServiceNow ITSM",
        "keywords": ["now assist", "servicenow ai"],
    },
    # Coding assistants
    "Cursor": {
        "vendor": "Anysphere",
        "agent_type": "coding_assistant",
        "autonomy": AutonomyLevel.AUTONOMOUS,
        "data_sensitivity": DataSensitivity.CONFIDENTIAL,
        "eu_risk_level": AIRiskLevel.LIMITED,
        "description": "IDE IA avec exécution de code autonome",
        "keywords": ["cursor", "cursor ai"],
    },
    "Amazon Q": {
        "vendor": "AWS",
        "agent_type": "copilot",
        "autonomy": AutonomyLevel.SEMI_AUTONOMOUS,
        "data_sensitivity": DataSensitivity.CONFIDENTIAL,
        "eu_risk_level": AIRiskLevel.LIMITED,
        "description": "Assistant IA AWS pour le développement et les opérations",
        "keywords": ["amazon q", "aws q", "codewhisperer"],
    },
}

# Permissions OAuth sensibles — leur présence augmente le risque
SENSITIVE_PERMISSIONS = {
    "Mail.Read": "Lecture des emails",
    "Mail.ReadWrite": "Lecture et écriture des emails",
    "Mail.Send": "Envoi d'emails",
    "Files.ReadWrite.All": "Accès complet aux fichiers",
    "Sites.ReadWrite.All": "Accès complet à SharePoint",
    "Chat.ReadWrite": "Lecture et écriture des messages Teams",
    "User.ReadWrite.All": "Modification des profils utilisateurs",
    "Directory.ReadWrite.All": "Modification de l'annuaire",
    "Application.ReadWrite.All": "Gestion des applications",
    "RoleManagement.ReadWrite.Directory": "Gestion des rôles admin",
}


@dataclass
class EntraDetection:
    """Résultat de la détection d'une application IA dans Entra ID."""
    app_display_name: str
    app_id: str
    service_principal_id: str
    publisher: str
    permissions: list[str]
    permission_labels: list[str]
    sensitive_permissions: list[str]
    user_count: int
    matched_known_app: Optional[str]
    created_date: str


@dataclass
class EntraScanResult:
    """Résultat complet du scan Entra ID."""
    tenant_id: str
    scan_date: str
    total_apps_scanned: int
    ai_apps_detected: int
    detections: list[EntraDetection]
    agents_created: list[AIAgent]


class EntraConnector:
    """
    Connecteur Entra ID pour la détection d'agents IA.

    Usage :
        connector = EntraConnector(tenant_id, client_id, client_secret)
        result = connector.scan()
        # result.agents_created contient les AIAgent détectés

    Mode démo :
        connector = EntraConnector.demo()
        result = connector.scan()
    """

    def __init__(self, tenant_id: str = "", client_id: str = "", client_secret: str = ""):
        self.tenant_id = tenant_id
        self.client_id = client_id
        self.client_secret = client_secret
        self.token: Optional[str] = None
        self._demo_mode = False

    @classmethod
    def demo(cls) -> "EntraConnector":
        """Crée un connecteur en mode démo avec des données simulées."""
        connector = cls()
        connector._demo_mode = True
        return connector

    def _get_token(self) -> str:
        """
        Obtient un token d'accès OAuth2 via client credentials flow.
        Endpoint : POST https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token
        """
        if self._demo_mode:
            return "demo-token"

        import urllib.request
        import urllib.parse

        url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"
        data = urllib.parse.urlencode({
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": "https://graph.microsoft.com/.default",
            "grant_type": "client_credentials",
        }).encode()

        req = urllib.request.Request(url, data=data, method="POST")
        req.add_header("Content-Type", "application/x-www-form-urlencoded")

        with urllib.request.urlopen(req) as resp:
            result = json.loads(resp.read())
            self.token = result["access_token"]
            return self.token

    def _graph_get(self, endpoint: str) -> dict:
        """Appel GET à l'API Microsoft Graph."""
        if self._demo_mode:
            return self._demo_data(endpoint)

        import urllib.request

        url = f"https://graph.microsoft.com/v1.0{endpoint}"
        req = urllib.request.Request(url)
        req.add_header("Authorization", f"Bearer {self.token}")
        req.add_header("Content-Type", "application/json")

        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())

    def _demo_data(self, endpoint: str) -> dict:
        """Données simulées pour le mode démo."""
        if "servicePrincipals" in endpoint and "appRoleAssignments" not in endpoint and "oauth2" not in endpoint:
            return {
                "value": [
                    {
                        "id": "sp-001",
                        "appId": "app-copilot-m365",
                        "displayName": "Microsoft 365 Copilot",
                        "publisherName": "Microsoft",
                        "appRoleAssignedTo": [{"id": f"user-{i}"} for i in range(500)],
                        "createdDateTime": "2025-06-15T10:00:00Z",
                    },
                    {
                        "id": "sp-002",
                        "appId": "app-github-copilot",
                        "displayName": "GitHub Copilot for Business",
                        "publisherName": "GitHub",
                        "appRoleAssignedTo": [{"id": f"dev-{i}"} for i in range(30)],
                        "createdDateTime": "2025-09-01T08:00:00Z",
                    },
                    {
                        "id": "sp-003",
                        "appId": "app-chatgpt",
                        "displayName": "ChatGPT Enterprise",
                        "publisherName": "OpenAI",
                        "appRoleAssignedTo": [{"id": f"emp-{i}"} for i in range(150)],
                        "createdDateTime": "2025-11-20T14:00:00Z",
                    },
                    {
                        "id": "sp-004",
                        "appId": "app-copilot-studio",
                        "displayName": "Microsoft Copilot Studio",
                        "publisherName": "Microsoft",
                        "appRoleAssignedTo": [{"id": f"builder-{i}"} for i in range(10)],
                        "createdDateTime": "2026-01-10T09:00:00Z",
                    },
                    {
                        "id": "sp-005",
                        "appId": "app-salesforce-einstein",
                        "displayName": "Salesforce Einstein AI",
                        "publisherName": "Salesforce",
                        "appRoleAssignedTo": [{"id": f"sales-{i}"} for i in range(80)],
                        "createdDateTime": "2025-03-01T11:00:00Z",
                    },
                    # Applications non-IA (doivent être filtrées)
                    {
                        "id": "sp-100",
                        "appId": "app-teams",
                        "displayName": "Microsoft Teams",
                        "publisherName": "Microsoft",
                        "appRoleAssignedTo": [{"id": f"all-{i}"} for i in range(1000)],
                        "createdDateTime": "2020-01-01T00:00:00Z",
                    },
                    {
                        "id": "sp-101",
                        "appId": "app-outlook",
                        "displayName": "Microsoft Outlook",
                        "publisherName": "Microsoft",
                        "appRoleAssignedTo": [{"id": f"all-{i}"} for i in range(1000)],
                        "createdDateTime": "2019-01-01T00:00:00Z",
                    },
                ],
            }
        elif "oauth2PermissionGrants" in endpoint:
            # Permissions déléguées simulées
            sp_id = endpoint.split("/")[2]
            perms_map = {
                "sp-001": ["Mail.Read", "Files.ReadWrite.All", "Chat.ReadWrite", "Calendar.Read"],
                "sp-002": ["User.Read", "Files.Read"],
                "sp-003": ["User.Read"],
                "sp-004": ["Directory.ReadWrite.All", "Sites.ReadWrite.All", "Mail.Send"],
                "sp-005": ["User.Read", "Contacts.Read"],
            }
            scopes = perms_map.get(sp_id, [])
            return {
                "value": [{"scope": " ".join(scopes)}] if scopes else [],
            }
        return {"value": []}

    def _match_known_app(self, display_name: str) -> Optional[str]:
        """
        Vérifie si un service principal correspond à une application IA connue.
        Retourne le nom de l'app connue ou None.
        Priorise les correspondances les plus spécifiques (mots-clés les plus longs).
        """
        name_lower = display_name.lower()
        best_match = None
        best_length = 0

        for app_name, config in KNOWN_AI_APPS.items():
            for keyword in config["keywords"]:
                if keyword.lower() in name_lower and len(keyword) > best_length:
                    best_match = app_name
                    best_length = len(keyword)

        return best_match

    def _get_permissions(self, sp_id: str) -> list[str]:
        """Récupère les permissions OAuth déléguées d'un service principal."""
        try:
            result = self._graph_get(f"/servicePrincipals/{sp_id}/oauth2PermissionGrants")
            permissions = []
            for grant in result.get("value", []):
                scopes = grant.get("scope", "").split()
                permissions.extend(scopes)
            return list(set(permissions))
        except Exception:
            return []

    def _classify_sensitivity(self, permissions: list[str]) -> DataSensitivity:
        """Détermine la sensibilité des données basée sur les permissions OAuth."""
        sensitive_found = [p for p in permissions if p in SENSITIVE_PERMISSIONS]

        if any(p in permissions for p in ["Directory.ReadWrite.All", "RoleManagement.ReadWrite.Directory"]):
            return DataSensitivity.SENSITIVE_PERSONAL
        elif any(p in permissions for p in ["Mail.ReadWrite", "Mail.Send", "Files.ReadWrite.All"]):
            return DataSensitivity.CONFIDENTIAL
        elif any(p in permissions for p in ["Mail.Read", "Chat.ReadWrite", "User.Read"]):
            return DataSensitivity.INTERNAL
        return DataSensitivity.PUBLIC

    def scan(self) -> EntraScanResult:
        """
        Scanne le tenant Entra ID et détecte les applications IA.

        Flux :
        1. Authentification (client credentials)
        2. Récupération de tous les service principals
        3. Filtrage : ne garder que les applications IA connues
        4. Pour chaque app IA : récupérer les permissions
        5. Créer les objets AIAgent correspondants
        """
        # Authentification
        self._get_token()

        # Récupérer les service principals
        sp_data = self._graph_get("/servicePrincipals?$top=999")
        all_sps = sp_data.get("value", [])

        detections = []
        agents = []

        for sp in all_sps:
            display_name = sp.get("displayName", "")
            matched = self._match_known_app(display_name)

            if matched is None:
                continue

            sp_id = sp.get("id", "")
            app_id = sp.get("appId", "")
            publisher = sp.get("publisherName", "")
            user_count = len(sp.get("appRoleAssignedTo", []))
            created = sp.get("createdDateTime", "")

            # Récupérer les permissions
            permissions = self._get_permissions(sp_id)
            sensitive = [p for p in permissions if p in SENSITIVE_PERMISSIONS]
            perm_labels = [SENSITIVE_PERMISSIONS[p] for p in sensitive]

            # Déterminer la sensibilité basée sur les permissions réelles
            known_config = KNOWN_AI_APPS[matched]
            actual_sensitivity = self._classify_sensitivity(permissions)

            # Prendre le niveau le plus élevé entre la config connue et les permissions
            if actual_sensitivity.risk_multiplier > known_config["data_sensitivity"].risk_multiplier:
                final_sensitivity = actual_sensitivity
            else:
                final_sensitivity = known_config["data_sensitivity"]

            detection = EntraDetection(
                app_display_name=display_name,
                app_id=app_id,
                service_principal_id=sp_id,
                publisher=publisher,
                permissions=permissions,
                permission_labels=perm_labels,
                sensitive_permissions=sensitive,
                user_count=user_count,
                matched_known_app=matched,
                created_date=created,
            )
            detections.append(detection)

            # Créer l'AIAgent
            agent_id = f"entra-{app_id}"
            agent = AIAgent(
                id=agent_id,
                name=display_name,
                description=known_config["description"],
                vendor=known_config["vendor"],
                agent_type=known_config["agent_type"],
                autonomy=known_config["autonomy"],
                data_sensitivity=final_sensitivity,
                eu_risk_level=known_config["eu_risk_level"],
                owner="Détecté via Entra ID",
                user_count=user_count,
                has_internet_access=True,
                has_file_access="Files" in " ".join(permissions),
                has_memory=True,
                tools=[],
                permissions=permissions,
                source="entra_id",
                entra_app_id=app_id,
            )
            agents.append(agent)

        return EntraScanResult(
            tenant_id=self.tenant_id or "demo-tenant",
            scan_date=datetime.utcnow().isoformat(),
            total_apps_scanned=len(all_sps),
            ai_apps_detected=len(detections),
            detections=detections,
            agents_created=agents,
        )

    def to_dict(self, result: EntraScanResult) -> dict:
        """Exporte le résultat du scan en dictionnaire."""
        return {
            "tenant_id": result.tenant_id,
            "scan_date": result.scan_date,
            "total_apps_scanned": result.total_apps_scanned,
            "ai_apps_detected": result.ai_apps_detected,
            "detections": [
                {
                    "app_name": d.app_display_name,
                    "app_id": d.app_id,
                    "publisher": d.publisher,
                    "permissions": d.permissions,
                    "sensitive_permissions": d.sensitive_permissions,
                    "sensitive_permission_labels": d.permission_labels,
                    "user_count": d.user_count,
                    "matched_known_app": d.matched_known_app,
                    "created_date": d.created_date,
                }
                for d in result.detections
            ],
            "agents": [
                {
                    "id": a.id,
                    "name": a.name,
                    "vendor": a.vendor,
                    "autonomy": a.autonomy.label,
                    "data_sensitivity": a.data_sensitivity.label,
                    "eu_risk_level": a.eu_risk_level.label,
                    "permissions": a.permissions,
                    "user_count": a.user_count,
                }
                for a in result.agents_created
            ],
        }
