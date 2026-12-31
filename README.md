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

    subgraph FRONTEND["🌐 FRONTEND — VERCEL"]
        direction TB

        APP["⚛️ React + Vite Application"]

        subgraph FEATURES["Citizen Services"]
            direction LR
            DISC["🔎 Scheme<br/>Discovery"]
            PROFILE["👤 Citizen<br/>Profile"]
            READY["📊 Readiness<br/>Summary"]
            ELIG["☑️ Eligibility<br/>Self-Assessment"]
            DOCS["📁 Document<br/>Tracker"]
        end

        STORAGE[("💾 Browser Session Storage<br/>Profile & User Selections")]

        APP --> DISC
        APP --> PROFILE
        APP --> READY
        APP --> ELIG
        APP --> DOCS

        PROFILE <-->|"Save / Restore"| STORAGE
        ELIG <-->|"Save / Restore"| STORAGE
        DOCS <-->|"Save / Restore"| STORAGE
        READY <-->|"Read Selections"| STORAGE
    end

    subgraph BACKEND["⚙️ BACKEND — RENDER"]
        direction TB

        API["🚀 FastAPI REST API"]

        subgraph SERVICES["V5 API Services"]
            direction LR
            SCHEME_API["Scheme Discovery<br/>& Details API"]
            ELIG_API["Eligibility<br/>Criteria API"]
            DOC_API["Required Documents<br/>API"]
        end

        API --> SCHEME_API
        API --> ELIG_API
        API --> DOC_API
    end

    subgraph DATABASE["🗄️ DATABASE — SUPABASE POSTGRESQL"]
        direction LR

        MASTER[("scheme_master_v5")]
        ELIG_TABLE[("scheme_eligibility_v5")]
        DOC_TABLE[("scheme_documents_v5")]
    end

    CITIZEN --> APP

    DISC -->|"HTTPS / REST"| API
    PROFILE -->|"Profile validation"| API
    READY -->|"Fetch scheme data"| API
    ELIG -->|"Fetch criteria"| ELIG_API
    DOCS -->|"Fetch documents"| DOC_API

    SCHEME_API --> MASTER
    ELIG_API --> ELIG_TABLE
    DOC_API --> DOC_TABLE

    classDef citizen fill:#142B3B,stroke:#53C7B0,color:#FFFFFF,stroke-width:2px;
    classDef app fill:#167C78,stroke:#0D5F5B,color:#FFFFFF,stroke-width:2px;
    classDef feature fill:#FFFFFF,stroke:#55A99B,color:#142B3B,stroke-width:1.5px;
    classDef storage fill:#E5F4EF,stroke:#167C78,color:#142B3B,stroke-width:2px;
    classDef api fill:#183E5A,stroke:#68B6D5,color:#FFFFFF,stroke-width:2px;
    classDef service fill:#EAF3FA,stroke:#4F91B5,color:#183E5A,stroke-width:1.5px;
    classDef database fill:#E8F1E8,stroke:#568A63,color:#173D29,stroke-width:2px;

    class CITIZEN citizen;
    class APP app;
    class DISC,PROFILE,READY,ELIG,DOCS feature;
    class STORAGE storage;
    class API api;
    class SCHEME_API,ELIG_API,DOC_API service;
    class MASTER,ELIG_TABLE,DOC_TABLE database;

    style FRONTEND fill:#EDF7F3,stroke:#167C78,stroke-width:2px,color:#142B3B
    style FEATURES fill:#F7FBF9,stroke:#88BFAF,stroke-width:1px,color:#142B3B
    style BACKEND fill:#EAF1F8,stroke:#315F80,stroke-width:2px,color:#142B3B
    style SERVICES fill:#F5F9FC,stroke:#8BAEC8,stroke-width:1px,color:#142B3B
    style DATABASE fill:#F0F6EF,stroke:#568A63,stroke-width:2px,color:#142B3B
```

### Deployment

| Layer | Technology | Platform |
|---|---|---|
| Frontend | React, TypeScript, Vite | Vercel |
| Backend | Python, FastAPI | Render |
| Database | PostgreSQL | Supabase |
| Data Storage | Browser Session Storage | Client-side |
| Version Control | Git & GitHub | GitHub |

**Live Application:** https://yojanasetu-phi.vercel.app

**GitHub Repository:** https://github.com/nitin25J/YOJANASETU
