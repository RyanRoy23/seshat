# SESHΛT

### Agentic AI Governance Scanner

**Évaluez, quantifiez et gouvernez les risques de l'IA agentique dans votre organisation.**

SESHAT est une plateforme open source d'évaluation de la posture de sécurité IA, basée sur l'[OWASP Agentic Top 10 (2026)](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) et le [EU AI Act](https://artificialintelligenceact.eu/).

---

## Le problème

Les organisations déploient des agents IA à un rythme exponentiel — Copilot dans Microsoft 365, ChatGPT Enterprise, des agents autonomes dans Salesforce, dans les pipelines CI/CD, dans Slack.

- **48%** des professionnels cyber identifient l'IA agentique comme le vecteur d'attaque n°1 pour 2026 ([Dark Reading](https://www.darkreading.com))
- **34%** seulement des entreprises ont des contrôles de sécurité spécifiques à l'IA
- **87%** des leaders voient les vulnérabilités IA comme le risque à la croissance la plus rapide ([WEF 2026](https://www.weforum.org/publications/global-cybersecurity-outlook-2026/))
- Le **EU AI Act** entre en vigueur le **2 août 2026** — amendes jusqu'à **35M€** ou **7% du CA mondial**

Les outils qui existent (agent-audit, agentic-radar, ship-safe, Microsoft Agent Governance Toolkit) sont conçus pour les **développeurs** — ils scannent du code dans un terminal.

Le **RSSI** qui doit répondre à sa direction *"quelle est notre exposition aux risques IA ?"* n'a rien. Le **DPO** qui doit prouver la conformité au EU AI Act, rien. Le **consultant GRC** qui arrive chez un client, rien.

**SESHAT comble ce gap.**

---

## Ce que fait SESHAT

### 1. Inventaire des agents IA

Avant d'évaluer les risques, il faut savoir ce qui existe. SESHAT dresse l'inventaire des agents IA déployés dans l'organisation : quels agents, quels accès, quel niveau d'autonomie, quelles données, qui est responsable.

**Connecteur Entra ID** — SESHAT se connecte à Azure via l'API Microsoft Graph et détecte automatiquement les applications IA déployées (Copilot, ChatGPT Enterprise, GitHub Copilot, Salesforce Einstein...) avec leurs permissions OAuth réelles. La différence entre déclarer et prouver.

### 2. Évaluation des risques — OWASP Agentic Top 10

Pour chaque agent, SESHAT évalue les 10 catégories de risques identifiées par l'OWASP :

| ID | Catégorie | Description |
|----|-----------|-------------|
| ASI-01 | Agent Goal Hijacking | Détournement des objectifs de l'agent via injection |
| ASI-02 | Tool Misuse & Exploitation | Utilisation malveillante des outils de l'agent |
| ASI-03 | Identity & Privilege Abuse | Abus de credentials et escalade de privilèges |
| ASI-04 | Supply Chain Vulnerabilities | Plugins, MCP servers et dépendances compromis |
| ASI-05 | Unexpected Code Execution | Exécution de code non prévue par l'agent |
| ASI-06 | Memory & Context Poisoning | Empoisonnement de la mémoire persistante |
| ASI-07 | Insecure Inter-Agent Comm | Communications inter-agents non sécurisées |
| ASI-08 | Cascading Failures | Cascade de défaillances entre agents et systèmes |
| ASI-09 | Human-Agent Trust Exploit | Exploitation de la confiance humain-agent |
| ASI-10 | Rogue Agents | Agents agissant en dehors de leur périmètre |

25 sous-exigences, chacune notée de 0 (non implémenté) à 3 (géré et mesuré).

### 3. Conformité EU AI Act

SESHAT vérifie la conformité aux obligations du EU AI Act pour les systèmes IA à haut risque :

- **Article 9** — Système de gestion des risques
- **Article 10** — Gouvernance des données
- **Article 11** — Documentation technique
- **Article 12** — Logging et traçabilité
- **Article 13** — Transparence
- **Article 14** — Contrôle humain
- **Article 15** — Cybersécurité et robustesse
- **Article 26** — Obligations des déployeurs

13 sous-exigences mappées sur les articles de la régulation.

### 4. Quantification financière

Chaque gap est traduit en impact financier estimé via la méthode ALE (Annualized Loss Expectancy). 7 types de scénarios d'incident : exfiltration de données, exécution de code malveillant, amende EU AI Act, compromission supply chain, escalade de privilèges, cascade de défaillances, agent rogue.

### 5. Rapport exécutif

Dashboard professionnel avec score global, spider chart OWASP, matrice de conformité EU AI Act, heatmap de risques, constellation des agents, exposition financière, plan de remédiation en 4 phases.

---

## Architecture

```
┌──────────────────────────────────────────┐
│              Frontend React              │
│  Dashboard · Évaluation · Constellation  │
│     Recharts · Tailwind · Animations     │
└──────────────────┬───────────────────────┘
                   │ API REST (JSON)
┌──────────────────▼───────────────────────┐
│            Backend FastAPI               │
│  Scoring Engine · Financial Engine       │
│  OWASP Framework · EU AI Act Framework   │
│  Entra ID Connector (MS Graph API)       │
└──────────────────┬───────────────────────┘
                   │
          ┌────────▼────────┐
          │     SQLite      │
          │   (v1 — local)  │
          └─────────────────┘
```

---

## Démarrage rapide

### Avec Docker (recommandé)

```bash
git clone https://github.com/RyanRoy23/seshat.git
cd seshat
docker compose up --build
```

- Frontend : http://localhost:3000
- Backend API : http://localhost:8000
- Documentation API : http://localhost:8000/docs

### Sans Docker

**Backend :**

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend :**

```bash
cd frontend
npm install
npm run dev
```

---

## API Endpoints

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `GET` | `/api/dashboard` | Données agrégées (scores, spider chart, exposition) |
| `GET` | `/api/agents` | Liste des agents IA inventoriés |
| `POST` | `/api/agents` | Ajouter un agent |
| `GET` | `/api/agents/{id}` | Détail d'un agent |
| `DELETE` | `/api/agents/{id}` | Supprimer un agent |
| `POST` | `/api/assessments/{id}` | Soumettre une évaluation |
| `GET` | `/api/assessments/{id}` | Résultats d'une évaluation |
| `POST` | `/api/inventory/scan-entra` | Scanner Entra ID |
| `GET` | `/api/frameworks/owasp` | Référentiel OWASP Agentic Top 10 |
| `GET` | `/api/frameworks/euai` | Référentiel EU AI Act |
| `GET` | `/api/organization` | Profil de l'organisation |
| `PUT` | `/api/organization` | Mettre à jour le profil |

---

## Stack technique

| Composant | Technologie |
|-----------|-------------|
| Backend | Python 3.12 · FastAPI |
| Frontend | React 18 · Vite · Tailwind CSS · Recharts |
| Connecteur | Microsoft Graph API (Entra ID) |
| Base de données | SQLite (v1) |
| Déploiement | Docker Compose |
| Référentiels | OWASP Agentic Top 10 (2026) · EU AI Act |

---

## Pourquoi "SESHAT" ?

Seshat (𓋇) est la déesse égyptienne de la sagesse, de l'écriture, de la mesure et des archives. Elle était la scribe divine — celle qui enregistrait, mesurait et évaluait toutes choses.

- Elle **mesurait les fondations** des temples → SESHAT mesure la posture de sécurité IA
- Elle **tenait les registres** → l'inventaire des agents IA
- Elle **comptait les richesses** → la quantification du risque financier
- Elle était **"Celle qui préside à la Maison des Livres"** → les référentiels OWASP et EU AI Act

Le **Λ** dans SESHΛT est une pyramide contenant un œil — symbole de surveillance et de mesure.

---

## Roadmap

### v1.0 (actuelle)
- [x] Référentiel OWASP Agentic Top 10 (25 sous-exigences)
- [x] Référentiel EU AI Act (13 sous-exigences)
- [x] Scoring pondéré avec grades A-F
- [x] Quantification financière (7 scénarios d'incident)
- [x] Connecteur Entra ID (10 applications IA connues)
- [x] Dashboard avec spider chart, heatmap, constellation
- [x] API REST (12 endpoints)
- [x] Docker Compose

### v2.0 (planifiée)
- [ ] Singapore IMDA Model AI Governance Framework
- [ ] ISO/IEC 42001 (Management System for AI)
- [ ] NIST AI Risk Management Framework
- [ ] Export PDF du rapport exécutif
- [ ] Persistance SQLite
- [ ] Benchmark sectoriel
- [ ] Connecteur AWS (IAM + Bedrock)

---

## Sources et références

- [OWASP Top 10 for Agentic Applications (2026)](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)
- [EU AI Act — Regulation (EU) 2024/1689](https://artificialintelligenceact.eu/)
- [IBM X-Force Threat Intelligence Index 2026](https://www.ibm.com/think/insights/more-2026-cyberthreat-trends)
- [WEF Global Cybersecurity Outlook 2026](https://www.weforum.org/publications/global-cybersecurity-outlook-2026/)
- [IBM Cost of a Data Breach Report 2025](https://www.ibm.com/reports/data-breach)
- [Singapore IMDA Model AI Governance Framework for Agentic AI (2026)](https://www.imda.gov.sg/)
- [Microsoft Agent Governance Toolkit](https://github.com/microsoft/agent-governance-toolkit)

---

## Auteur

**Ryan Roy TASSEH TAGNY**
Master 2 Cybersécurité & Cloud — IPSSI Lyon
Certifié ISO/IEC 27001:2022 · ISC2 CC

- GitHub : [@RyanRoy23](https://github.com/RyanRoy23)
- LinkedIn : [Ryan Roy TASSEH TAGNY](https://www.linkedin.com/in/ryan-roy-tasseh-tagny/)

---

## Licence

MIT — voir [LICENSE](LICENSE)
