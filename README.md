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

## Problem Statement

India has numerous Central and State Government schemes designed to support citizens across areas such as education, healthcare, agriculture, employment, housing, and social welfare.

However, discovering relevant schemes and understanding their application requirements can be difficult. Information is often distributed across different government portals and sources, making it challenging for citizens to identify suitable schemes, understand eligibility criteria, and prepare the required documents.

### Key Challenges

- **Scattered Information:** Scheme details are spread across multiple government websites and portals.
- **Difficult Scheme Discovery:** Citizens may struggle to find schemes relevant to their needs and circumstances.
- **Complex Eligibility Requirements:** Eligibility conditions can be difficult to understand and review.
- **Document Preparation:** Citizens may be uncertain about which documents are required for an application.
- **Application Readiness:** There is no unified place in the platform to review eligibility criteria and track document preparation together.

## Proposed Solution

YOJANASETU provides a unified platform for discovering government schemes and preparing for their applications.

It brings scheme information, eligibility self-assessment, document tracking, and application-readiness guidance into a single citizen-friendly interface.

### How YOJANASETU Addresses These Challenges

| Challenge | YOJANASETU Solution |
|---|---|
| Scattered scheme information | Unified Central and State scheme discovery |
| Difficulty finding relevant schemes | Search, filters, and category-based exploration |
| Complex eligibility conditions | Interactive eligibility self-assessment |
| Uncertainty about required documents | Scheme-wise document checklist |
| Lack of preparation tracking | Document status tracking and readiness summary |

## Problem-to-Solution Workflow

```mermaid
flowchart TB
    subgraph PROBLEM["Existing Challenges"]
        P1["Scattered Government Scheme Information"]
        P2["Difficulty Discovering Relevant Schemes"]
        P3["Complex Eligibility Requirements"]
        P4["Unclear Document Requirements"]
        P5["Application Preparation Difficulties"]

        P1 --> P2
        P2 --> P3
        P3 --> P4
        P4 --> P5
    end

    P5 --> SOLUTION["YOJANASETU Platform"]

    subgraph PLATFORM["Unified Citizen Experience"]
        S1["Central & State Scheme Discovery"]
        S2["Interactive Eligibility Self-Assessment"]
        S3["Required Document Checklist"]
        S4["Document Status Tracking"]
        S5["Application Readiness Summary"]

        S1 --> S2
        S2 --> S3
        S3 --> S4
        S4 --> S5
    end

    SOLUTION --> S1

    classDef blueBlock fill:#174A78,stroke:#0D2F50,color:#FFFFFF,stroke-width:2px;
    class P1,P2,P3,P4,P5,SOLUTION,S1,S2,S3,S4,S5 blueBlock;

    style PROBLEM fill:#E6F0FA,stroke:#174A78,stroke-width:2px,color:#102A43
    style PLATFORM fill:#E6F0FA,stroke:#174A78,stroke-width:2px,color:#102A43
```

**Project Objective:** To make government scheme information easier to discover and understand while helping citizens systematically review eligibility requirements, organize documents, and assess their application preparation status.

**Important:** YOJANASETU is an informational and application-readiness platform. Its eligibility checklist is a citizen-led self-assessment, not an official eligibility decision. Final eligibility and application approval remain with the respective government authorities.
