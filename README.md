# OpsPilot AI 🚀
### AI-Powered DevOps Incident Detection & Investigation Platform

OpsPilot AI is an AI-powered DevOps incident investigation platform that combines infrastructure monitoring, Kubernetes observability, log analysis and AI agents to automatically investigate operational incidents.

It integrates **Prometheus, Alertmanager, Grafana, Loki, Kubernetes, LangGraph and Google Gemini** to collect infrastructure evidence, identify probable root causes and generate structured incident investigation reports.

Instead of manually correlating metrics, logs, container states and Kubernetes events, OpsPilot AI brings the investigation process together in one platform.

**Project Goal:** Build an intelligent incident investigation assistant that helps DevOps and Site Reliability Engineering (SRE) teams understand infrastructure failures faster.

---

## ✨ Features

### 1. Automated Incident Detection
- Monitors application performance and infrastructure health.
- Detects repeated HTTP 500 errors.
- Detects Kubernetes deployments with zero available replicas.
- Detects containers entering `CrashLoopBackOff`.
- Routes firing and resolved alerts through Alertmanager.

### 2. AI-Powered Incident Investigation
- Uses Google Gemini for incident analysis.
- Uses LangGraph to orchestrate the investigation workflow.
- Collects evidence from multiple monitoring sources.
- Identifies probable root causes.
- Generates structured investigation reports.
- Provides suggested remediation steps for human operators.

### 3. Multi-Source Evidence Collection

**Prometheus**
- Application availability.
- HTTP error metrics.
- Alert state.
- Kubernetes deployment availability.
- Container restart and failure metrics.

**Grafana Loki**
- Application error logs.
- Structured application events.
- Relevant log records associated with incidents.

**Kubernetes API**
- Pod status and readiness.
- Container restart counts.
- Current and previous container states.
- Previous container logs.
- Deployment replica availability.
- Deployment conditions.
- Kubernetes warning events.

### 4. Incident Management
- SQLite-based persistent incident storage.
- Incident fingerprint-based deduplication.
- Firing and resolved incident tracking.
- Investigation status tracking.
- Evidence validation status.
- Operator feedback collection.

### 5. Interactive Dashboard
- Streamlit-based incident dashboard.
- Incident statistics.
- Recent incident history.
- AI-generated root-cause reports.
- Suggested operator actions.
- Incident feedback and investigation status.

### 6. Security and Reliability
- Namespace-scoped Kubernetes RBAC.
- Read-only Kubernetes investigation access.
- Kubernetes credentials mounted into the application as read-only files.
- Environment-based API key configuration.
- Evidence coverage validation.
- Background investigation execution.

---

## 🏗️ Architecture

```mermaid
flowchart TB
    A["Sample Application"] --> B["Prometheus"]
    A --> C["Grafana Alloy"]
    C --> D["Grafana Loki"]

    K["Kubernetes Cluster"] --> KS["kube-state-metrics"]
    KS --> B

    B --> AM["Alertmanager"]
    AM --> W["FastAPI Webhook"]

    W --> LG["LangGraph Investigation Agent"]

    LG --> P["Prometheus Evidence"]
    LG --> L["Loki Log Evidence"]
    LG --> API["Kubernetes API Evidence"]

    P --> G["Google Gemini"]
    L --> G
    API --> G

    G --> V["Evidence Validation"]
    V --> DB[("SQLite Incident Database")]

    DB --> REST["FastAPI Incident API"]
    REST --> UI["Streamlit Dashboard"]

    B --> GF["Grafana"]
    D --> GF
```

### Incident Investigation Flow

1. Prometheus monitors application and Kubernetes metrics.
2. Alert rules detect abnormal infrastructure conditions.
3. Alertmanager sends firing or resolved notifications to FastAPI.
4. FastAPI registers incidents and prevents duplicate investigations.
5. LangGraph starts the investigation workflow in a background task.
6. Evidence collectors retrieve Prometheus metrics, Loki logs and Kubernetes information.
7. Gemini analyzes the collected evidence.
8. The validation node checks evidence coverage and corroboration.
9. The report is stored in SQLite.
10. The Streamlit dashboard displays the investigation results.

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Language | Python 3.12 |
| Backend | FastAPI |
| AI Model | Google Gemini |
| Agent Framework | LangGraph |
| Data Validation | Pydantic |
| Monitoring | Prometheus |
| Alert Management | Alertmanager |
| Log Aggregation | Grafana Loki |
| Log Collection | Grafana Alloy |
| Kubernetes Monitoring | kube-state-metrics |
| Containerization | Docker, Docker Compose |
| Orchestration | Kubernetes |
| Visualization | Grafana |
| Incident Dashboard | Streamlit |
| Database | SQLite |
| API Testing | HTTPX |

---

## 📂 Project Structure

```text
OpsPilot-AI/
│
├── app/
│   ├── main.py
│   │
│   ├── agent/
│   │   ├── graph.py
│   │   └── state.py
│   │
│   ├── api/
│   │   └── incidents.py
│   │
│   ├── schemas/
│   │   └── incident.py
│   │
│   ├── services/
│   │   └── incident_store.py
│   │
│   └── tools/
│       ├── prometheus.py
│       ├── loki.py
│       └── kubernetes.py
│
├── dashboard/
│   └── app.py
│
├── monitoring/
│   ├── prometheus/
│   │   ├── prometheus.yml
│   │   └── rules/
│   │       ├── http-errors.yml
│   │       └── kubernetes-alerts.yml
│   │
│   ├── alertmanager/
│   │   └── alertmanager.yml
│   │
│   ├── loki/
│   │   └── loki-config.yaml
│   │
│   ├── alloy/
│   │   └── config.alloy
│   │
│   ├── grafana/
│   │   └── provisioning/
│   │
│   ├── kube-state-metrics.yaml
│   ├── k8s-readonly-rbac.yaml
│   ├── opspilot-crash-demo.yaml
│   └── opspilot-crash-demo-healthy.yaml
│
├── sample-app/
│   ├── Dockerfile
│   └── requirements.txt
│
├── scripts/
│   ├── run_investigation.py
│   ├── run_k8s_investigation.py
│   ├── test_gemini.py
│   └── test_kubernetes.py
│
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── .dockerignore
└── .gitignore
```

---

## 🚨 Implemented Incident Scenarios

OpsPilot AI currently supports three primary alert scenarios.

### Scenario 1: Application HTTP 500 Errors

**Alert:** `HighHTTP500Errors`

Prometheus detects repeated HTTP 500 errors generated by the sample application.

Investigation evidence includes:
- HTTP error counter.
- HTTP error increase over five minutes.
- Application availability.
- Relevant Loki error logs.
- Alert status.

Gemini analyzes the evidence and identifies the probable cause of the application failure.

### Scenario 2: Kubernetes Deployment Unavailable

**Alert:** `KubernetesDeploymentUnavailable`

Prometheus detects when a monitored Kubernetes deployment has zero available replicas.

Investigation evidence includes:
- Desired replicas.
- Ready replicas.
- Available replicas.
- Deployment conditions.
- Pod readiness.
- Kubernetes events.

### Scenario 3: Kubernetes CrashLoopBackOff

**Alert:** `KubernetesPodCrashLoop`

Prometheus detects containers entering `CrashLoopBackOff` using kube-state-metrics.

This scenario is particularly important because a replacement pod can fail while an older replica remains healthy.

The investigation collects:
- Pod name and container name.
- Container restart count.
- Waiting reason.
- Previous termination reason.
- Exit code.
- Previous container logs.
- Deployment availability.
- Kubernetes warning events.

This allows OpsPilot AI to detect container failures even when the deployment still has an available replica.

---

## ⚙️ Installation and Setup

### Prerequisites

Make sure the following are installed:

- Python 3.12 or later.
- Docker Desktop.
- Docker Compose.
- Kubernetes enabled in Docker Desktop.
- kubectl.
- Git.
- Google Gemini API key.

The supplied Kubernetes manifests and connectivity configuration are designed for Docker Desktop Kubernetes.

### 1. Clone the Repository

```powershell
git clone https://github.com/YOUR_USERNAME/OpsPilot-AI.git

cd OpsPilot-AI
```

Replace `YOUR_USERNAME` with your GitHub username.

### 2. Create a Python Virtual Environment

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy the environment template:

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure:

```env
GEMINI_API_KEY=your-private-gemini-api-key

GEMINI_MODEL=gemini-3.5-flash-lite

PROMETHEUS_URL=http://prometheus:9090

LOKI_URL=http://loki:3100

GRAFANA_ADMIN_USER=admin

GRAFANA_ADMIN_PASSWORD=your-strong-local-password
```

Never commit your actual `.env` file or expose your API key.

### 4. Prepare Kubernetes

Enable Kubernetes in Docker Desktop.

Verify your Kubernetes configuration:

```powershell
kubectl config current-context

kubectl get nodes
```

Create the project namespace:

```powershell
kubectl create namespace opspilot-lab
```

Apply the read-only Kubernetes permissions:

```powershell
kubectl apply -f monitoring/k8s-readonly-rbac.yaml
```

Deploy kube-state-metrics:

```powershell
kubectl apply -f monitoring/kube-state-metrics.yaml

kubectl rollout status deployment/kube-state-metrics `
    -n opspilot-lab --timeout=120s
```

### 5. Configure Kubernetes Credentials

Create the credentials directory:

```powershell
New-Item -ItemType Directory -Force .\secrets\k8s
```

Generate a Kubernetes service-account token:

```powershell
$token = kubectl create token opspilot-investigator `
    -n opspilot-lab --duration=1h

[System.IO.File]::WriteAllText(
    "$PWD\secrets\k8s\token",
    $token.Trim(),
    [System.Text.Encoding]::ASCII
)
```

Export the Kubernetes cluster CA certificate:

```powershell
$config = kubectl config view --raw -o json |
    ConvertFrom-Json

$currentContext = $config.contexts |
    Where-Object { $_.name -eq $config.'current-context' }

$cluster = $config.clusters |
    Where-Object { $_.name -eq $currentContext.context.cluster }

$caData = $cluster.cluster.'certificate-authority-data'

if (-not $caData) {
    throw "Kubernetes CA certificate data was not found."
}

[System.IO.File]::WriteAllBytes(
    "$PWD\secrets\k8s\ca.crt",
    [Convert]::FromBase64String($caData)
)
```

The application reads the token and certificate from:

```text
secrets/
└── k8s/
    ├── token
    └── ca.crt
```

These files are excluded from Git.

**Important:** The example token is short-lived. Generate a fresh token when it expires.

### 6. Start the Monitoring Stack

Build and start the containers:

```powershell
docker compose up -d --build
```

Check the running containers:

```powershell
docker compose ps
```

### 7. Start the Streamlit Dashboard

In a separate PowerShell terminal:

```powershell
cd OpsPilot-AI

.\.venv\Scripts\Activate.ps1

python -m streamlit run .\dashboard\app.py --server.port 8501
```

Keep this terminal running while using the dashboard.

---

## 🌐 Application URLs

| Service | URL |
|---|---|
| OpsPilot AI Dashboard | http://localhost:8501 |
| FastAPI Backend | http://localhost:8001 |
| FastAPI Documentation | http://localhost:8001/docs |
| Prometheus | http://localhost:9090 |
| Alertmanager | http://localhost:9093 |
| Grafana | http://localhost:3000 |
| Loki | http://localhost:3100 |

Grafana credentials are configured in `.env`.

---

## 🔌 API Endpoints

FastAPI exposes the following endpoints:

| HTTP Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Application health status |
| GET | `/metrics` | Prometheus metrics |
| POST | `/webhook/alerts` | Receives Alertmanager notifications |
| GET | `/api/incidents` | Lists recent incidents |
| GET | `/api/incidents/{incident_key}` | Retrieves incident details |
| POST | `/api/incidents/{incident_key}/feedback` | Submits operator feedback |
| GET | `/api/stats` | Returns incident statistics |

Interactive API documentation:

http://localhost:8001/docs

---

## 🧪 Testing the Kubernetes Failure Scenario

The project includes a deliberately crashing Kubernetes deployment to demonstrate incident detection.

Apply the failure simulation:

```powershell
kubectl apply -f monitoring/opspilot-crash-demo.yaml
```

Inspect the pods:

```powershell
kubectl get pods -n opspilot-lab `
    -l app=opspilot-crash-demo
```

The container should eventually enter:

```text
CrashLoopBackOff
```

Check the previous container logs:

```powershell
kubectl logs -n opspilot-lab `
    -l app=opspilot-crash-demo `
    --previous
```

Prometheus detects the failure, Alertmanager sends the notification, and OpsPilot starts the AI investigation automatically.

To test recovery:

```powershell
kubectl apply -f monitoring/opspilot-crash-demo-healthy.yaml

kubectl rollout status deployment/opspilot-crash-demo `
    -n opspilot-lab --timeout=120s
```

Wait for Prometheus and Alertmanager to process the resolution before restoring the failure manifest for another fresh alert test.

---

## 📊 Verified Project Capabilities

The following capabilities have been implemented and tested during development:

- Prometheus monitoring of application metrics.
- Alertmanager firing and resolved alert notifications.
- Automated HTTP 500 incident investigations.
- Kubernetes API integration.
- Namespace-scoped read-only RBAC.
- kube-state-metrics integration.
- Kubernetes deployment availability monitoring.
- Kubernetes CrashLoopBackOff detection.
- Automatic Kubernetes alert delivery to FastAPI.
- LangGraph investigation orchestration.
- Gemini-generated incident reports.
- Evidence coverage validation.
- SQLite incident persistence.
- Fingerprint-based duplicate notification handling.
- Incident REST API.
- Operator feedback functionality.
- Streamlit dashboard.

**End-to-end Kubernetes test:** A real CrashLoopBackOff condition was detected by Prometheus, automatically forwarded through Alertmanager to FastAPI, investigated using Gemini, validated and saved in SQLite.

---

## 🧠 AI Investigation Design

The LangGraph workflow contains three primary stages:

**1. Collect Evidence**

Collects evidence from:
- Prometheus.
- Loki.
- Kubernetes API.

**2. Analyze Incident**

Sends structured incident evidence to Gemini and generates:
- Probable root cause.
- Supporting evidence.
- Confidence assessment.
- Suggested actions.

**3. Validate Report**

Checks whether the report has sufficient supporting evidence and assigns an investigation validation status.

The validation status represents evidence coverage and corroboration. It is not an independent semantic fact-check of every AI-generated statement.

The AI-generated confidence value is also not a statistically calibrated probability.

---

## 🔐 Security Considerations

- API credentials are stored in environment variables.
- `.env` is excluded from Git.
- Kubernetes tokens and certificates are excluded from Git.
- Kubernetes investigation permissions are namespace-scoped and read-only.
- Kubernetes credentials are mounted into the application container as read-only files.
- Logs and external evidence are treated as untrusted input by the AI investigation workflow.
- The agent recommends remediation actions but does not independently execute infrastructure changes.
- The NodePort metrics endpoint is intended for a local development environment and must not be exposed publicly without appropriate security controls.

---

## 🚀 Future Enhancements

Potential improvements for future versions:

- Multi-cluster Kubernetes investigation.
- More infrastructure failure scenarios.
- Incident correlation across services.
- Historical incident analysis.
- Enhanced root-cause verification.
- Human-approved remediation workflows.
- Production-grade database integration.
- Authentication and role-based access control.
- CI/CD integration.
- Automated testing and deployment pipelines.

---

## 💡 Why This Project?

Traditional monitoring systems can tell engineers that something has failed, but the investigation still requires manually examining metrics, logs, container states and deployment events.

OpsPilot AI explores how AI agents can assist with this investigation process by combining observability data and infrastructure context into structured incident reports.

It demonstrates the practical integration of:

- DevOps and SRE concepts.
- Kubernetes administration.
- Infrastructure monitoring.
- Python backend engineering.
- AI agent orchestration.
- Evidence-driven incident investigation.

The project is designed as an AI-assisted operational tool, with human engineers retaining control over infrastructure decisions and remediation.

---

## 👨‍💻 Author

**OpsPilot AI — Personal Engineering Project**

Built with Python, Kubernetes, Prometheus, Grafana, LangGraph and Google Gemini.

GitHub: https://github.com/ramesh-subburam/OpsPilot-AI

---

## 📄 License

No open-source license has been added yet. Until a license is selected, the project is publicly visible but reuse and redistribution are not automatically granted.


## 📸 Project Screenshots

### 1. AI Incident Investigation Dashboard

View incident history, investigation reports, validation results and operator feedback.

![OpsPilot AI Incident Dashboard](docs/screenshots/1.png)

![OpsPilot AI Incident Dashboard](docs/screenshots/3.png)

![OpsPilot AI Incident Dashboard](docs/screenshots/4.png)

![OpsPilot AI Incident Dashboard](docs/screenshots/5.png)

![OpsPilot AI Incident Dashboard](docs/screenshots/6.png)

### 2. Grafana Monitoring Dashboard

Monitor application performance and infrastructure metrics through Grafana.

![Grafana Monitoring Dashboard](docs/screenshots/7.png)

### 3. Kubernetes CrashLoop Detection

Prometheus detects containers entering the CrashLoopBackOff state.

![Prometheus Kubernetes CrashLoop](docs/screenshots/8.png)

