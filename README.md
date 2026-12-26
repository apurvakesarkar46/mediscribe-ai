# MediScribe AI

### AI-Powered Multilingual Clinical Documentation Platform

<p align="center">
  <strong>Intelligent Clinical Documentation. Simplified Healthcare Workflows.</strong>
</p>

<p align="center">
  An AI-powered healthcare documentation platform integrating audio processing, speech recognition, medical NLP, SOAP note generation, chatbot assistance, and PDF documentation.
</p>

---

## Table of Contents

1. [Project Overview](#-project-overview)
2. [Problem Statement](#-problem-statement)
3. [Key Features](#-key-features)
4. [System Architecture](#-system-architecture)
5. [Technology Stack](#-technology-stack)
6. [Project Structure](#-project-structure)
7. [Application Workflow](#-application-workflow)
8. [Installation and Setup](#-installation-and-setup)
9. [Running the Application](#-running-the-application)
10. [API Documentation](#-api-documentation)
11. [Database and Migrations](#-database-and-migrations)
12. [Testing](#-testing)
13. [Security and Privacy](#-security-and-privacy)
14. [Future Enhancements](#-future-enhancements)
15. [License](#-license)

---

## 1. Project Overview

**MediScribe AI** is a full-stack healthcare technology application designed to simplify outpatient department (OPD) clinical documentation through artificial intelligence.

The platform aims to reduce repetitive documentation activities by integrating audio processing, automatic speech recognition, medical natural language processing, AI-assisted clinical note generation, conversational assistance, and PDF report generation.

It follows a modular architecture consisting of a frontend application and a Python-based backend powered by FastAPI.

### Project Highlights

| Component | Description |
|:---|:---|
| Application | AI-powered clinical documentation platform |
| Domain | Healthcare Technology |
| Frontend | Vite-based web application |
| Backend | Python and FastAPI |
| Audio Processing | Audio service module |
| Speech Recognition | Automatic speech recognition service |
| Medical NLP | Medical text processing |
| Clinical Documentation | SOAP note generation |
| Conversational AI | Chatbot service |
| Report Generation | PDF documentation |
| Database | SQLAlchemy ORM |
| Migrations | Alembic |

## 2. Problem Statement

Clinical documentation is an essential part of healthcare workflows. However, manually recording consultations, organizing medical information, preparing clinical notes, and generating reports can be time-consuming.

Common challenges include:

- Manual documentation of consultation details.
- Time-consuming transcription of patient conversations.
- Difficulty organizing unstructured clinical information.
- Repetitive preparation of clinical notes.
- Inconsistent documentation formats.
- Additional administrative workload.

MediScribe AI aims to address these challenges through an integrated AI-assisted documentation workflow.

## 3. Key Features

### 3.1 Audio Processing

A dedicated audio service provides the foundation for processing audio-related application workflows.

**Module:** `backend/app/services/audio/audio_service.py`

### 3.2 Automatic Speech Recognition

The transcription service supports speech-to-text processing for audio-based workflows.

**Module:** `backend/app/services/transcription/asr_service.py`

### 3.3 Medical Natural Language Processing

The medical NLP module provides functionality for processing medical text and supporting structured information extraction.

**Module:** `backend/app/services/nlp/medical_nlp.py`

### 3.4 AI-Assisted SOAP Documentation

The SOAP service supports structured clinical documentation using four standard sections.

| Section | Description |
|:---|:---|
| Subjective | Patient-reported symptoms and medical history |
| Objective | Observations and examination findings |
| Assessment | Clinical assessment |
| Plan | Proposed care and follow-up plan |

**Module:** `backend/app/services/llm/soap_service.py`

### 3.5 AI Chatbot

A dedicated chatbot service supports conversational interactions within the application.

**Module:** `backend/app/services/chatbot/chatbot_service.py`

### 3.6 PDF Documentation

The documentation service provides PDF generation functionality for clinical documentation workflows.

**Module:** `backend/app/services/documentation/pdf_service.py`

### 3.7 Database and Background Processing

The backend includes database utilities, schema migration support, synthetic development data initialization, and background worker modules.

---

## 4. System Architecture

MediScribe AI follows a modular client-server architecture.

```mermaid
flowchart TD
    A[User] --> B[Frontend Application]

    B --> C[API Communication]
    C --> D[FastAPI Backend]

    D --> E[Authentication and API Layer]

    E --> F[Audio Processing]
    E --> G[Speech Recognition]
    E --> H[Medical NLP]
    E --> I[SOAP Documentation]
    E --> J[Chatbot Service]
    E --> K[PDF Generation]

    E --> L[SQLAlchemy ORM]
    L --> M[(Application Database)]

    E --> N[Background Workers]
    O[Alembic Migrations] --> M
```

### Architecture Components

| Layer | Responsibility |
|:---|:---|
| Presentation Layer | User interaction through the frontend |
| API Communication | Communication between frontend and backend |
| API Layer | Handles HTTP requests through FastAPI |
| Authentication Layer | Supports application authentication |
| Service Layer | Executes modular application functionality |
| AI Processing Layer | Audio, transcription, NLP, and documentation services |
| Data Access Layer | Database operations through SQLAlchemy |
| Migration Layer | Database schema version management |
| Worker Layer | Background application processing |

---

## 5. Technology Stack

| Category | Technology |
|:---|:---|
| Programming Language | Python |
| Frontend Language | JavaScript |
| Frontend Tooling | Vite |
| Backend Framework | FastAPI |
| API Server | Uvicorn |
| Data Validation | Pydantic |
| Database ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Authentication Libraries | Python-JOSE, Passlib |
| Audio Processing | Python-based audio services |
| Speech Recognition | ASR service module |
| Medical Text Processing | Medical NLP service |
| AI Documentation | SOAP service module |
| PDF Documentation | PDF service module |
| Testing | Pytest |
| Version Control | Git |
| Repository Hosting | GitHub |

---

## 6. Project Structure

```text
mediscribe-ai/
│
├── backend/
│   │
│   ├── app/
│   │   ├── main.py
│   │   │
│   │   ├── schemas/
│   │   │
│   │   ├── services/
│   │   │   ├── audio/
│   │   │   │   └── audio_service.py
│   │   │   │
│   │   │   ├── chatbot/
│   │   │   │   └── chatbot_service.py
│   │   │   │
│   │   │   ├── documentation/
│   │   │   │   └── pdf_service.py
│   │   │   │
│   │   │   ├── llm/
│   │   │   │   └── soap_service.py
│   │   │   │
│   │   │   ├── nlp/
│   │   │   │   └── medical_nlp.py
│   │   │   │
│   │   │   └── transcription/
│   │   │       └── asr_service.py
│   │   │
│   │   ├── utils/
│   │   │   ├── ids.py
│   │   │   └── seed.py
│   │   │
│   │   └── workers/
│   │       └── jobs.py
│   │
│   ├── migrations/
│   │   ├── versions/
│   │   │   └── 066079422efe_initial_schema.py
│   │   └── env.py
│   │
│   ├── tests/
│   │   └── test_api_e2e.py
│   │
│   └── requirements.txt
│
├── frontend/
│   ├── public/
│   ├── src/
│   └── package.json
│
├── .gitignore
├── README.md
└── LICENSE
```

---

## 7. Application Workflow

The application is designed around an integrated clinical documentation workflow.

```mermaid
flowchart TD
    A[User Opens Application]
    B[Frontend Interface]
    C[Submit Clinical Information]
    D[Audio Processing]
    E[Speech-to-Text Transcription]
    F[Medical NLP Processing]
    G[SOAP Note Generation]
    H[Review and Edit Documentation]
    I[PDF Generation]
    J[Clinical Documentation Output]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
```

*This represents the intended high-level workflow. Actual execution depends on the implemented frontend and backend integrations.*

---

## 8. Installation and Setup

Follow the instructions below to run MediScribe AI locally on Windows.

### 8.1 Prerequisites

Install the following development tools:

| Software | Purpose |
|:---|:---|
| Python 3.11 | Backend development |
| Node.js | Frontend runtime |
| npm | Frontend package management |
| Git | Version control |
| Visual Studio Code | Development environment |

Verify the installations:

```powershell
python --version
node --version
npm --version
git --version
```

### 8.2 Clone the Repository

```powershell
git clone <YOUR_GITHUB_REPOSITORY_URL>

cd mediscribe-ai
```

### 8.3 Backend Setup

Navigate to the backend directory:

```powershell
cd backend
```

Create a virtual environment:

```powershell
python -m venv venv
```

Activate the environment:

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Activate the environment again:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Verify installed dependencies:

```powershell
python -m pip list
```

### 8.4 Frontend Setup

Open a second PowerShell terminal.

Navigate to the frontend directory:

```powershell
cd frontend
```

Install frontend dependencies:

```powershell
npm install
```

---

## 9. Running the Application

MediScribe AI requires both frontend and backend services to run simultaneously.

### 9.1 Start the Backend Server

Open the first PowerShell terminal and navigate to the backend directory:

```powershell
cd "C:\Users\APURVA\Downloads\mediscribe-ai\mediscribe-ai\backend"
```

Activate the virtual environment:

```powershell
.\venv\Scripts\Activate.ps1
```

Start the FastAPI server:

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

**Expected Backend Output**

```text
INFO:     Will watch for changes in these directories:
          [...\mediscribe-ai\backend]

INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Started reloader process

INFO:     Started server process
INFO:     Waiting for application startup.

INFO:     Seeded MediScribe AI database with synthetic demo records.
INFO:     MediScribe AI backend started (env=development)

INFO:     Application startup complete.
```

<details>
<summary><strong>Backend startup details</strong></summary>

- Uvicorn successfully starts the ASGI server.
- The application completes its startup process.
- Synthetic demo records are seeded into the development database.
- The FastAPI application becomes available for incoming requests.

</details>

### 9.2 Start the Frontend Server

Open a second PowerShell terminal.

Navigate to the frontend directory:

```powershell
cd "C:\Users\APURVA\Downloads\mediscribe-ai\mediscribe-ai\frontend"
```

Install dependencies if required:

```powershell
npm install
```

Start the development server:

```powershell
npm run dev
```

**Expected Vite Development Output**

```text
VITE ready

Local:   http://localhost:5173/
```

The actual output and port depend on the frontend configuration.

### 9.3 Access the Application

| Service | URL |
|:---|:---|
| Frontend Application | http://localhost:5173 |
| Backend API | http://127.0.0.1:8000 |
| Swagger Documentation | http://127.0.0.1:8000/docs |
| ReDoc Documentation | http://127.0.0.1:8000/redoc |

**Important:** Keep both terminal windows open while using the application.

---

## 10. API Documentation

The backend uses FastAPI to provide REST API functionality and automatically generated API documentation.

### Swagger UI

```text
http://127.0.0.1:8000/docs
```

### ReDoc

```text
http://127.0.0.1:8000/redoc
```

The interactive documentation allows developers to:

- Explore registered API endpoints.
- Review request and response schemas.
- Inspect supported operations.
- Test API requests.
- Understand API validation responses.

Refer to the live Swagger documentation for the actual registered endpoint list.

---

## 11. Database and Migrations

The backend uses SQLAlchemy for database interaction and Alembic for database schema migration management.

### Database Components

| Component | Responsibility |
|:---|:---|
| SQLAlchemy | Object-relational database mapping |
| Alembic | Database schema migrations |
| Seed Utilities | Synthetic development data initialization |
| Migration Scripts | Database schema version history |

### Apply Existing Migrations

Run from the backend directory:

```powershell
alembic upgrade head
```

### Generate a New Migration

```powershell
alembic revision --autogenerate -m "describe_schema_change"
```

Database configuration must match the connection settings expected by the application.

---

## 12. Testing

The backend includes an end-to-end API test module.

Run all tests:

```powershell
python -m pytest
```

Run a specific test file:

```powershell
python -m pytest tests/test_api_e2e.py
```

Run tests with detailed output:

```powershell
python -m pytest -v
```

Review test results before preparing a production release.

---

## 13. Security and Privacy

MediScribe AI is designed for healthcare-related documentation workflows. Responsible handling of clinical information is an important consideration.

Security considerations include:

- JWT-related authentication support.
- Environment-based configuration for sensitive settings.
- Database access through an ORM layer.
- Separation of application services and API logic.
- Synthetic demo records for development.
- Protection of sensitive configuration values.

**Medical Disclaimer:** MediScribe AI is a software development project and is not a substitute for professional medical judgment, diagnosis, or treatment. AI-generated clinical documentation must be reviewed by an authorized healthcare professional.

---

## 14. Future Enhancements

Potential areas for future development include:

- Advanced multilingual speech recognition.
- Improved medical terminology extraction.
- Enhanced clinical entity recognition.
- More accurate AI-assisted SOAP note generation.
- Expanded language support.
- Enhanced conversational AI capabilities.
- Integration with healthcare information systems.
- Advanced clinical reporting and analytics.
- Expanded automated testing.
- Production deployment, monitoring, and observability.

---

Example Git workflow:

```bash
git checkout -b feature/your-feature-name

git add .

git commit -m "Add: describe your changes"

git push origin feature/your-feature-name
```

---

## License

This project is distributed under the license specified in the repository's `LICENSE` file.

---

<p align="center">
  <strong>MediScribe AI</strong>
  <br>
  Intelligent Clinical Documentation. Simplified Healthcare Workflows.
</p>
