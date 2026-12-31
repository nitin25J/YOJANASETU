# YOJANASETU 🇮🇳
### Government Scheme Discovery & Application Readiness Platform

**Discover the right schemes. Understand the requirements. Prepare with confidence.**

YOJANASETU is a citizen-centric GovTech platform designed to simplify government scheme discovery in India. It helps citizens explore relevant Central and State Government schemes, understand their benefits, review eligibility criteria through interactive self-assessment, track required documents, and monitor application readiness.

By bringing essential scheme information into one unified platform, YOJANASETU makes it easier for citizens to understand available opportunities and prepare for government scheme applications.

> **Disclaimer:** YOJANASETU provides scheme discovery and application-readiness guidance. Final eligibility decisions and application approvals remain with the respective government authorities. Applications are completed through official government channels.

---

## 🏗️ System Architecture

```mermaid
flowchart TB

    CITIZEN(["👤 Citizen"])

    subgraph FRONTEND["FRONTEND — VERCEL"]
        direction TB

        APP["React + Vite Application"]

        subgraph FEATURES["CITIZEN SERVICES"]
            direction LR
            DISC["Scheme Discovery"]
            PROFILE["Citizen Profile"]
            READY["Readiness Summary"]
            ELIG["Eligibility Self-Assessment"]
            DOCS["Document Tracker"]
        end

        STORAGE[("Browser Session Storage<br/>Profile & User Selections")]

        APP --> DISC
        APP --> PROFILE
        APP --> READY
        APP --> ELIG
        APP --> DOCS

        PROFILE <-->|Save / Restore| STORAGE
        ELIG <-->|Save / Restore| STORAGE
        DOCS <-->|Save / Restore| STORAGE
        READY <-->|Read Selections| STORAGE
    end

    subgraph BACKEND["BACKEND — RENDER"]
        direction TB

        API["FastAPI REST API"]

        subgraph SERVICES["V5 API SERVICES"]
            direction LR
            SCHEME_API["Scheme Discovery<br/>& Details API"]
            ELIG_API["Eligibility Criteria API"]
            DOC_API["Required Documents API"]
        end

        API --> SCHEME_API
        API --> ELIG_API
        API --> DOC_API
    end

    subgraph DATABASE["DATABASE — SUPABASE POSTGRESQL"]
        direction LR

        MASTER[("scheme_master_v5")]
        ELIG_TABLE[("scheme_eligibility_v5")]
        DOC_TABLE[("scheme_documents_v5")]
    end

    CITIZEN --> APP

    DISC --> API
    PROFILE --> API
    READY --> API
    ELIG --> ELIG_API
    DOCS --> DOC_API

    SCHEME_API --> MASTER
    ELIG_API --> ELIG_TABLE
    DOC_API --> DOC_TABLE

    classDef dark fill:#102A43,stroke:#071B2E,color:#FFFFFF,stroke-width:2px;
    classDef primary fill:#174A78,stroke:#0E3559,color:#FFFFFF,stroke-width:2px;
    classDef medium fill:#28689E,stroke:#174A78,color:#FFFFFF,stroke-width:1.5px;
    classDef light fill:#DCEAF7,stroke:#5284B4,color:#102A43,stroke-width:1.5px;
    classDef storage fill:#BBD4EC,stroke:#28689E,color:#102A43,stroke-width:2px;
    classDef database fill:#C8DDF0,stroke:#28689E,color:#102A43,stroke-width:2px;

    class CITIZEN dark;
    class APP primary;
    class DISC,PROFILE,READY,ELIG,DOCS light;
    class STORAGE storage;
    class API primary;
    class SCHEME_API,ELIG_API,DOC_API medium;
    class MASTER,ELIG_TABLE,DOC_TABLE database;

    style FRONTEND fill:#EAF2FA,stroke:#28689E,stroke-width:2px,color:#102A43
    style FEATURES fill:#F3F7FC,stroke:#5284B4,stroke-width:1px,color:#102A43
    style BACKEND fill:#DCEAF7,stroke:#174A78,stroke-width:2px,color:#102A43
    style SERVICES fill:#EAF2FA,stroke:#5284B4,stroke-width:1px,color:#102A43
    style DATABASE fill:#EAF2FA,stroke:#174A78,stroke-width:2px,color:#102A43
```

## Technology Stack

| Layer | Technology | Deployment |
|---|---|---|
| Frontend | React, TypeScript, Vite | Vercel |
| Backend | Python, FastAPI | Render |
| Database | PostgreSQL | Supabase |
| Client Storage | Browser Session Storage | Browser |
| Version Control | Git, GitHub | GitHub |

**Live Application:** https://yojanasetu-phi.vercel.app

**GitHub Repository:** https://github.com/nitin25J/YOJANASETU
