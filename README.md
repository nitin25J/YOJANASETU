# YOJANASETU

### Government Scheme Discovery & Application Readiness Platform

**Discover the right schemes. Understand the requirements. Prepare with confidence.**

YOJANASETU is a citizen-centric GovTech platform that simplifies government scheme discovery in India. It helps citizens explore relevant Central and State Government schemes, understand their benefits, review eligibility criteria through interactive self-assessment, track required documents, and monitor application readiness.

Instead of navigating scattered scheme information, citizens get a unified and easy-to-understand experience to prepare for government scheme applications.

> **Note:** YOJANASETU is a guidance and application-readiness platform. Final eligibility and application approval remain with the respective government authorities. Applications are completed through official government channels.

---

## System Architecture

```mermaid
flowchart TB
    U["Citizen"]

    subgraph FRONTEND["Frontend — Vercel"]
        UI["React + Vite Application"]
        DISC["Scheme Discovery"]
        PROFILE["Citizen Profile"]
        ELIG["Eligibility Self-Assessment"]
        DOC["Document Tracker"]
        READY["Readiness Summary"]

        UI --> DISC
        UI --> PROFILE
        UI --> ELIG
        UI --> DOC
        UI --> READY

        STORE[("Browser Session Storage<br/>Profile & User Selections")]
        PROFILE <--> STORE
        ELIG <--> STORE
        DOC <--> STORE
        READY <--> STORE
    end

    subgraph BACKEND["Backend — Render"]
        API["FastAPI REST API"]
        MASTER["Scheme Discovery & Details"]
        ELIGAPI["Eligibility Criteria API"]
        DOCAPI["Required Documents API"]

        API --> MASTER
        API --> ELIGAPI
        API --> DOCAPI
    end

    subgraph DATABASE["Database — Supabase PostgreSQL"]
        SM[("scheme_master_v5")]
        SE[("scheme_eligibility_v5")]
        SD[("scheme_documents_v5")]
    end

    U --> UI
    DISC --> API
    PROFILE --> API
    ELIG --> ELIGAPI
    DOC --> DOCAPI
    READY --> API

    MASTER --> SM
    ELIGAPI --> SE
    DOCAPI --> SD

    classDef blueBlock fill:#174A78,stroke:#0D2F50,color:#FFFFFF,stroke-width:2px;

    class U,UI,DISC,PROFILE,ELIG,DOC,READY,STORE,API,MASTER,ELIGAPI,DOCAPI,SM,SE,SD blueBlock;

    style FRONTEND fill:#E6F0FA,stroke:#174A78,stroke-width:2px,color:#102A43
    style BACKEND fill:#D5E5F5,stroke:#174A78,stroke-width:2px,color:#102A43
    style DATABASE fill:#E6F0FA,stroke:#174A78,stroke-width:2px,color:#102A43
```

---

**Live Application:** [https://yojanasetu-phi.vercel.app](https://yojanasetu-phi.vercel.app)

**GitHub Repository:** [https://github.com/nitin25J/YOJANASETU](https://github.com/nitin25J/YOJANASETU)
