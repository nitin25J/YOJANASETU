# YOJANASETU.

### Government Scheme Discovery & Application Readiness Platform

**Discover the right schemes. Understand the requirements. Prepare with confidence.**

YOJANASETU is a citizen-centric GovTech platform that simplifies government scheme discovery in India. It helps citizens explore relevant Central and State Government schemes, understand their benefits, review eligibility criteria through interactive self-assessment, track required documents, and monitor application readiness.

Instead of navigating scattered scheme information, citizens get a unified and easy-to-understand experience to prepare for government scheme applications.

> **Note:** YOJANASETU is a guidance and application-readiness platform. Final eligibility and application approval remain with the respective government authorities. Applications are completed through official government channels.

---

## System Architecture

```mermaid
%%{init: {"theme":"dark","themeVariables":{"background":"#0D1117","primaryColor":"#174A78","primaryTextColor":"#FFFFFF","primaryBorderColor":"#0D2F50","lineColor":"#B8C1CC","secondaryColor":"#174A78","tertiaryColor":"#0D1117","clusterBkg":"#0D1117","clusterBorder":"#0D1117"}}}%%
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

    style FRONTEND fill:#0D1117,stroke:#0D1117,color:#FFFFFF
    style BACKEND fill:#0D1117,stroke:#0D1117,color:#FFFFFF
    style DATABASE fill:#0D1117,stroke:#0D1117,color:#FFFFFF

    linkStyle default stroke:#B8C1CC,stroke-width:1.5px;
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
%%{init: {"theme":"dark","themeVariables":{"background":"#0D1117","primaryColor":"#174A78","primaryTextColor":"#FFFFFF","primaryBorderColor":"#0D2F50","lineColor":"#B8C1CC","secondaryColor":"#174A78","tertiaryColor":"#0D1117","clusterBkg":"#0D1117","clusterBorder":"#0D1117"}}}%%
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

    style PROBLEM fill:#0D1117,stroke:#0D1117,color:#FFFFFF
    style PLATFORM fill:#0D1117,stroke:#0D1117,color:#FFFFFF

    linkStyle default stroke:#B8C1CC,stroke-width:1.5px;
```

**Project Objective:** To make government scheme information easier to discover and understand while helping citizens systematically review eligibility requirements, organize documents, and assess their application preparation status.

**Important:** YOJANASETU is an informational and application-readiness platform. Its eligibility checklist is a citizen-led self-assessment, not an official eligibility decision. Final eligibility and application approval remain with the respective government authorities.


## Key Features

YOJANASETU combines scheme discovery and application preparation tools into one platform.

### 1. Government Scheme Discovery

Explore Central and State Government schemes through a unified discovery interface.

- Browse the complete scheme catalogue.
- Search schemes using keywords.
- Filter by government level, state, category, and verification status.
- Open individual scheme details.

### 2. Citizen Profile

Maintain a citizen profile to organize information relevant to scheme exploration and application preparation.

- Enter profile information through the platform.
- Use the profile as a reference while reviewing scheme requirements.
- Reset profile information through the available reset option.

### 3. Interactive Eligibility Self-Assessment

Review scheme-specific eligibility criteria through an interactive checklist.

- View eligibility conditions for individual schemes.
- Mark criteria during self-assessment.
- Support criteria grouped using AND/OR relationships.
- Preserve selections separately for each scheme during the browser session.

The checklist helps citizens review requirements; it does not produce an official eligible or ineligible decision.

### 4. Document Tracker

Track the preparation status of documents required by individual schemes.

Each document can be assigned one of three statuses:

| Status | Meaning |
|---|---|
| HAVE_IT | The document is already available. |
| NEED_TO_OBTAIN | The document still needs to be obtained. |
| NOT_SURE | The citizen is unsure whether the document is available. |

Document selections are maintained separately for each scheme during the browser session.

### 5. Application Readiness Summary

Get a consolidated view of application preparation for a selected scheme.

- Review profile information.
- Review eligibility self-assessment selections.
- Check required document statuses.
- Identify documents that still need attention.
- View a preparation summary based on the information entered.

The readiness summary is a preparation aid, not a government-issued eligibility certificate or approval.

## Feature Workflow

```mermaid
%%{init: {"theme":"dark","themeVariables":{"background":"#0D1117","primaryColor":"#174A78","primaryTextColor":"#FFFFFF","primaryBorderColor":"#0D2F50","lineColor":"#B8C1CC","secondaryColor":"#174A78","tertiaryColor":"#0D1117","clusterBkg":"#0D1117","clusterBorder":"#0D1117"}}}%%
flowchart TD
    A["Citizen Opens YOJANASETU"]
    B["Discover Government Schemes"]
    C["Select a Scheme"]
    D["View Scheme Overview"]
    E["Review Eligibility Criteria"]
    F["Complete Self-Assessment"]
    G["Review Required Documents"]
    H["Update Document Status"]
    I["View Application Readiness Summary"]
    J["Continue Through Official Government Channel"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J

    classDef blueBlock fill:#174A78,stroke:#0D2F50,color:#FFFFFF,stroke-width:2px;

    class A,B,C,D,E,F,G,H,I,J blueBlock;

    linkStyle default stroke:#B8C1CC,stroke-width:1.5px;
```

## User Experience Highlights

- Clean and responsive interface for desktop, tablet, and mobile screens.
- Unified scheme discovery and detailed scheme information.
- Interactive checklists for eligibility self-assessment and document tracking.
- Scheme-specific browser session storage for user selections.
- Clear distinction between preparation guidance and official government decisions.

## Technology Stack

YOJANASETU is built using a modern full-stack architecture with a React-based frontend, Python FastAPI backend, and Supabase PostgreSQL database.

### Frontend

| Technology | Purpose |
|---|---|
| React | Component-based user interface |
| TypeScript / JavaScript | Frontend application logic |
| Vite | Development server and production build |
| Browser Session Storage | Stores profile and scheme-specific user selections during the session |
| Vercel | Frontend hosting and deployment |

### Backend

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| FastAPI | REST API development |
| Uvicorn | ASGI server |
| Render | Backend hosting and deployment |

### Database

| Technology | Purpose |
|---|---|
| PostgreSQL | Relational database |
| Supabase | Managed PostgreSQL database platform |

### V5 Database Structure

The V5 application uses three primary database tables:

| Table | Responsibility |
|---|---|
| `scheme_master_v5` | Stores scheme details, benefits, application steps, and master information |
| `scheme_eligibility_v5` | Stores scheme eligibility criteria |
| `scheme_documents_v5` | Stores required document information and checklist data |

## Technology Architecture

```mermaid
%%{init: {"theme":"dark","themeVariables":{"background":"#0D1117","primaryColor":"#174A78","primaryTextColor":"#FFFFFF","primaryBorderColor":"#0D2F50","lineColor":"#B8C1CC","secondaryColor":"#174A78","tertiaryColor":"#0D1117","clusterBkg":"#0D1117","clusterBorder":"#0D1117"}}}%%
flowchart TB
    USER["Citizen"]

    subgraph FRONTEND["Frontend — Vercel"]
        REACT["React Application"]
        VITE["Vite"]
        SESSION["Browser Session Storage"]
        REACT --> VITE
        REACT <--> SESSION
    end

    subgraph BACKEND["Backend — Render"]
        FASTAPI["Python FastAPI"]
        UVICORN["Uvicorn ASGI Server"]
        FASTAPI --> UVICORN
    end

    subgraph DATABASE["Database — Supabase"]
        POSTGRES[("PostgreSQL")]
        MASTER[("scheme_master_v5")]
        ELIGIBILITY[("scheme_eligibility_v5")]
        DOCUMENTS[("scheme_documents_v5")]

        POSTGRES --> MASTER
        POSTGRES --> ELIGIBILITY
        POSTGRES --> DOCUMENTS
    end

    USER --> REACT
    REACT <-->|REST API Requests| FASTAPI
    FASTAPI <--> POSTGRES

    classDef blueBlock fill:#174A78,stroke:#0D2F50,color:#FFFFFF,stroke-width:2px;
    class USER,REACT,VITE,SESSION,FASTAPI,UVICORN,POSTGRES,MASTER,ELIGIBILITY,DOCUMENTS blueBlock;

    style FRONTEND fill:#0D1117,stroke:#0D1117,color:#FFFFFF
    style BACKEND fill:#0D1117,stroke:#0D1117,color:#FFFFFF
    style DATABASE fill:#0D1117,stroke:#0D1117,color:#FFFFFF

    linkStyle default stroke:#B8C1CC,stroke-width:1.5px;
```

### Deployment Links

- **Frontend:** [YOJANASETU Web Application](https://yojanasetu-phi.vercel.app)
- **Backend:** [YOJANASETU API](https://yojanasetu-backend-ps0d.onrender.com)
- **GitHub:** [Source Code Repository](https://github.com/nitin25J/YOJANASETU)


## Backend API Reference

YOJANASETU uses a REST API developed with FastAPI to retrieve government scheme information from the V5 database.

The frontend communicates with the backend through HTTP requests. The API provides separate endpoints for scheme discovery, scheme details, eligibility criteria, and required documents.

### Base URL

**Production Backend:**

`https://yojanasetu-backend-ps0d.onrender.com`

### API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks backend service health. |
| GET | `/api/v1/v5/schemes` | Retrieves the V5 scheme catalogue. |
| GET | `/api/v1/v5/schemes/{scheme_id}` | Retrieves details of a specific scheme. |
| GET | `/api/v1/v5/schemes/{scheme_id}/eligibility` | Retrieves eligibility criteria for a scheme. |
| GET | `/api/v1/v5/schemes/{scheme_id}/documents` | Retrieves required documents for a scheme. |

### Endpoint Details

**1. Scheme Catalogue**

`GET /api/v1/v5/schemes`

Retrieves the available V5 government scheme catalogue for the discovery interface.

**2. Scheme Details**

`GET /api/v1/v5/schemes/{scheme_id}`

Retrieves the detailed information associated with a selected scheme, including its available overview information, benefits, and application steps.

**3. Eligibility Criteria**

`GET /api/v1/v5/schemes/{scheme_id}/eligibility`

Retrieves the eligibility criteria associated with a particular scheme for citizen-led self-assessment.

**4. Required Documents**

`GET /api/v1/v5/schemes/{scheme_id}/documents`

Retrieves the required document information used by the scheme-wise document tracker.

**5. Health Check**

`GET /health`

Provides a health-check endpoint for monitoring the backend service.

## API Request Flow

```mermaid id="apiflow"
%%{init: {"theme":"dark","themeVariables":{"background":"#0D1117","primaryColor":"#174A78","primaryTextColor":"#FFFFFF","primaryBorderColor":"#0D2F50","lineColor":"#B8C1CC","secondaryColor":"#174A78","tertiaryColor":"#0D1117","clusterBkg":"#0D1117","clusterBorder":"#0D1117"}}}%%
flowchart TD
    A["YOJANASETU Frontend"]
    B["FastAPI Backend"]
    C["Scheme Catalogue API"]
    D["Scheme Details API"]
    E["Eligibility Criteria API"]
    F["Required Documents API"]
    G[("Supabase PostgreSQL V5")]

    A --> B
    B --> C
    B --> D
    B --> E
    B --> F

    C --> G
    D --> G
    E --> G
    F --> G

    G --> C
    G --> D
    G --> E
    G --> F

    C --> A
    D --> A
    E --> A
    F --> A

    classDef blueBlock fill:#174A78,stroke:#0D2F50,color:#FFFFFF,stroke-width:2px;
    class A,B,C,D,E,F,G blueBlock;

    linkStyle default stroke:#B8C1CC,stroke-width:1.5px;
```

### API Documentation

FastAPI provides interactive API documentation for exploring available backend routes.

- **Swagger UI:** [Open API Documentation](https://yojanasetu-backend-ps0d.onrender.com/docs)
- **ReDoc:** [View API Reference](https://yojanasetu-backend-ps0d.onrender.com/redoc)

**API Design Note:** The V5 endpoints retrieve scheme information and support the platform's discovery and preparation workflows. Eligibility is not automatically evaluated, and the API does not issue official eligibility decisions or application approvals.


## Database Design & Data Management

YOJANASETU uses a structured V5 database design to organize government scheme information into three dedicated PostgreSQL tables. This separation keeps scheme details, eligibility criteria, and document requirements organized for the frontend and backend services.

### V5 Database Tables

| Database Table | Stored Information |
|---|---|
| `scheme_master_v5` | Scheme identity, descriptions, benefits, application steps, and other scheme details |
| `scheme_eligibility_v5` | Scheme-specific eligibility information and normalized criteria |
| `scheme_documents_v5` | Scheme-specific document information and checklist items |

### V5 Dataset Overview

The imported V5 dataset contains:

| Data Component | Imported Records / Items |
|---|---:|
| Government schemes | 83 |
| Central Government schemes | 54 |
| State Government schemes | 29 |
| Benefit items | 182 |
| Application steps | 249 |
| Normalized eligibility criteria | 1,134 |
| Document checklist items | 637 |

The catalogue contains both Central and State Government schemes, allowing citizens to explore scheme information through a single interface.

### Data Organization

```mermaid id="dbdesign"
%%{init: {"theme":"dark","themeVariables":{"background":"#0D1117","primaryColor":"#174A78","primaryTextColor":"#FFFFFF","primaryBorderColor":"#0D2F50","lineColor":"#B8C1CC","secondaryColor":"#174A78","tertiaryColor":"#0D1117","clusterBkg":"#0D1117","clusterBorder":"#0D1117"}}}%%
flowchart TB
    SOURCE["V5 Excel Dataset"]

    subgraph DATABASE["Supabase PostgreSQL — V5"]
        MASTER[("scheme_master_v5<br/>Scheme Details")]
        ELIGIBILITY[("scheme_eligibility_v5<br/>Eligibility Criteria")]
        DOCUMENTS[("scheme_documents_v5<br/>Required Documents")]
    end

    SOURCE --> MASTER
    SOURCE --> ELIGIBILITY
    SOURCE --> DOCUMENTS

    MASTER --> API["FastAPI Backend"]
    ELIGIBILITY --> API
    DOCUMENTS --> API

    API --> FRONTEND["YOJANASETU Frontend"]

    classDef blueBlock fill:#174A78,stroke:#0D2F50,color:#FFFFFF,stroke-width:2px;
    class SOURCE,MASTER,ELIGIBILITY,DOCUMENTS,API,FRONTEND blueBlock;

    style DATABASE fill:#0D1117,stroke:#0D1117,color:#FFFFFF

    linkStyle default stroke:#B8C1CC,stroke-width:1.5px;
```

### Data Import & Integrity

- V5 data is imported into dedicated V5 database tables.
- The import process supports repeat execution without creating duplicate imported records.
- The existing V4.1 database tables are retained separately and were not modified during the V5 migration.
- The backend retrieves V5 information through dedicated repository and API layers.
- Scheme information is organized to support discovery, eligibility self-assessment, and document tracking.

### Data Handling Principles

1. **Structured Storage:** Scheme details, eligibility information, and document requirements are maintained in separate tables.
2. **Consistent Retrieval:** Dedicated backend services retrieve the relevant scheme information.
3. **Migration Safety:** V5 data is kept separate from the legacy V4.1 database structure.
4. **User Selection Separation:** Profile and checklist selections are maintained in browser session storage rather than being treated as official government records.


## Testing & Quality Assurance

YOJANASETU underwent backend, frontend, integration, and responsive user-interface testing to verify the functionality and reliability of the V5 application.

### 1. Backend Testing

- **108 backend tests passed.**
- Validated V5 repository and API functionality.
- Tested scheme details, eligibility criteria, and document retrieval.
- Checked citizen-facing responses for null values, empty strings, placeholders, and internal metadata leakage.

### 2. Frontend Testing

- **17 frontend tests passed.**
- Tested scheme discovery and filtering.
- Tested scheme overview and interactive eligibility checklists.
- Tested document status tracking and readiness summary.
- Verified scheme-specific session storage behavior.

### 3. End-to-End Testing

- **8 out of 8 Chrome end-to-end scenarios passed.**
- Verified key user journeys across scheme discovery and application preparation.
- Tested interactions between the frontend and backend APIs.

### 4. API & Data Validation

The complete V5 catalogue was checked through automated HTTP validation.

| Validation Area | Result |
|---|---:|
| Schemes covered | 83 |
| HTTP requests checked | 269 |
| Failed checks | 0 |
| Duplicate issues | 0 |
| Invalid URL issues | 0 |
| Citizen-facing data leakage issues | 0 |

### 5. Responsive UI Testing

The application was checked across desktop, tablet, and mobile viewport sizes.

| Device Category | Viewport |
|---|---|
| Desktop | 1440 × 900 |
| Tablet | 768 × 1024 |
| Mobile | 390 × 844 |

**Responsive validation:** 18 out of 18 checks passed, with no horizontal overflow or browser errors reported.

### Quality Assurance Summary

```mermaid id="qaflow"
%%{init: {"theme":"dark","themeVariables":{"background":"#0D1117","primaryColor":"#174A78","primaryTextColor":"#FFFFFF","primaryBorderColor":"#0D2F50","lineColor":"#B8C1CC","secondaryColor":"#174A78","tertiaryColor":"#0D1117","clusterBkg":"#0D1117","clusterBorder":"#0D1117"}}}%%
flowchart TD
    A["YOJANASETU Quality Assurance"]
    B["Backend Testing<br/>108 Tests Passed"]
    C["Frontend Testing<br/>17 Tests Passed"]
    D["Chrome End-to-End<br/>8 of 8 Passed"]
    E["API & Data Validation<br/>269 Requests Checked"]
    F["Responsive UI Testing<br/>18 of 18 Passed"]
    G["Production Build Verification"]
    H["QA Validation Completed"]

    A --> B
    A --> C
    A --> D
    A --> E
    A --> F
    B --> G
    C --> G
    D --> G
    E --> G
    F --> G
    G --> H

    classDef blueBlock fill:#174A78,stroke:#0D2F50,color:#FFFFFF,stroke-width:2px;
    class A,B,C,D,E,F,G,H blueBlock;

    linkStyle default stroke:#B8C1CC,stroke-width:1.5px;
```

**Build Verification:** The frontend production build completed successfully, and the project passed the recorded backend, frontend, end-to-end, and responsive validation checks.

## Security & Data Handling

YOJANASETU follows security-conscious practices for database access, environment configuration, and user-session data handling.

### 1. Database Access Control

- V5 database tables are protected using PostgreSQL Row Level Security (RLS).
- Direct privileges for `PUBLIC`, `anon`, and `authenticated` roles are revoked on the V5 tables.
- Database access is handled through the backend rather than exposing database credentials in the frontend.
- V4.1 legacy tables remain separate from the V5 application data structure.

### 2. Environment Variable Management

- Database connection details are configured through environment variables.
- Local credentials are maintained in `backend/.env`.
- Environment files containing secrets are excluded from version control.
- Sensitive configuration values are not hardcoded into frontend source code.
- Production configuration is maintained through the hosting platform's environment settings.

### 3. User Data Handling

YOJANASETU stores profile information and user checklist selections in browser `sessionStorage`.

This includes:
- Citizen profile selections.
- Eligibility self-assessment selections.
- Scheme-specific document statuses.

These selections are maintained separately for each scheme and are intended for the active browser session. They are not stored as official government records.

### 4. Responsible Eligibility Handling

- Eligibility criteria are presented for citizen-led self-assessment.
- The platform does not automatically declare a citizen eligible or ineligible.
- Readiness summaries reflect the information and selections provided by the citizen.
- Final eligibility decisions and application approvals remain with the respective government authorities.

## Security & Data Flow

```mermaid
%%{init: {"theme":"dark","themeVariables":{"background":"#0D1117","primaryColor":"#174A78","primaryTextColor":"#FFFFFF","primaryBorderColor":"#0D2F50","lineColor":"#B8C1CC","secondaryColor":"#174A78","tertiaryColor":"#0D1117","clusterBkg":"#0D1117","clusterBorder":"#0D1117"}}}%%
flowchart TD
    USER["Citizen"]
    
    subgraph FRONTEND["Frontend Application"]
        UI["React User Interface"]
        SESSION[("Browser Session Storage<br/>Profile & Checklist Selections")]
        UI <--> SESSION
    end

    subgraph BACKEND["Backend Application"]
        API["FastAPI REST API"]
        CONFIG["Environment-Based Configuration"]
    end

    subgraph DATABASE["Supabase PostgreSQL"]
        RLS["Row Level Security"]
        TABLES[("V5 Scheme Tables")]
        RLS --> TABLES
    end

    USER --> UI
    UI <-->|API Requests| API
    CONFIG --> API
    API <--> RLS

    classDef blueBlock fill:#174A78,stroke:#0D2F50,color:#FFFFFF,stroke-width:2px;
    class USER,UI,SESSION,API,CONFIG,RLS,TABLES blueBlock;

    style FRONTEND fill:#0D1117,stroke:#0D1117,color:#FFFFFF
    style BACKEND fill:#0D1117,stroke:#0D1117,color:#FFFFFF
    style DATABASE fill:#0D1117,stroke:#0D1117,color:#FFFFFF

    linkStyle default stroke:#B8C1CC,stroke-width:1.5px;
```

**Security Objective:** Keep database credentials on the backend, restrict direct access to V5 database tables, and keep citizen preparation selections separate from official government records.

## Future Enhancements

YOJANASETU provides a foundation for improving access to government scheme information and application preparation. The following enhancements represent potential future development directions.

### 1. User Authentication & Persistent Profiles
- Introduce secure citizen account registration and login.
- Enable profile information to persist across sessions.
- Allow citizens to revisit their saved scheme preparation progress.

### 2. Multilingual Support
- Introduce regional language support.
- Make scheme descriptions, eligibility criteria, and document guidance easier to understand.
- Improve accessibility for citizens across different parts of India.

### 3. Advanced Scheme Discovery
- Improve search and filtering capabilities.
- Introduce more personalized scheme discovery based on citizen-provided profile information.
- Provide improved navigation across Central and State Government schemes.

### 4. Document Management
- Explore secure document upload and organization.
- Enable citizens to manage document availability across multiple schemes.
- Improve document preparation and tracking workflows.

### 5. Accessibility & User Experience
- Improve accessibility for users with different needs.
- Continue refining mobile responsiveness and navigation.
- Make scheme information easier to understand through clearer explanations and guidance.

### 6. Government Data Integration
- Explore integrations with official government information sources and APIs where available.
- Improve the process of keeping scheme information updated.
- Provide clearer source references for scheme details.

## Future Development Roadmap

```mermaid id="future-roadmap"
%%{init: {"theme":"dark","themeVariables":{"background":"#0D1117","primaryColor":"#174A78","primaryTextColor":"#FFFFFF","primaryBorderColor":"#0D2F50","lineColor":"#B8C1CC","secondaryColor":"#174A78","tertiaryColor":"#0D1117","clusterBkg":"#0D1117","clusterBorder":"#0D1117"}}}%%
flowchart TD
    A["YOJANASETU Current Platform"]
    B["Persistent Citizen Profiles"]
    C["Multilingual Experience"]
    D["Advanced Scheme Discovery"]
    E["Improved Document Management"]
    F["Accessibility Enhancements"]
    G["Official Government Data Integration"]
    H["Expanded Citizen-Centric Platform"]

    A --> B
    A --> C
    A --> D
    A --> E
    A --> F
    A --> G

    B --> H
    C --> H
    D --> H
    E --> H
    F --> H
    G --> H

    classDef blueBlock fill:#174A78,stroke:#0D2F50,color:#FFFFFF,stroke-width:2px;
    class A,B,C,D,E,F,G,H blueBlock;

    linkStyle default stroke:#B8C1CC,stroke-width:1.5px;
```

**Note:** These are proposed enhancements and are not represented as currently implemented features.
