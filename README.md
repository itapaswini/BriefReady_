# BriefReady

### Clarity Before Commitment.

BriefReady is an AI-powered client brief analysis tool that transforms unstructured project requests into structured, evidence-backed requirements.

It identifies ambiguity, highlights missing project information, generates targeted clarification questions, and produces a revised project brief after client answers are submitted.

**Core principle: AI proposes. Python verifies.**

---

## Live Demo

- **Application:** https://briefready-2-kpqq.onrender.com
- **Backend Health:** https://briefready-1-n0i9.onrender.com/health
- **API Documentation:** https://briefready-1-n0i9.onrender.com/docs

---

## The Problem

Client requests often contain incomplete requirements, vague expectations, and unclear responsibilities.

Starting development without resolving these gaps can lead to scope creep, misunderstandings, delayed delivery, and avoidable rework.

BriefReady helps identify these issues before project work begins.

## Features

- **Requirement Extraction:** Extracts deliverables, features, constraints, deadlines, and responsibilities.
- **Evidence Verification:** Checks extracted requirements against the original client request using source quotes.
- **Requirement Classification:** Distinguishes confirmed requirements from unclear or unsupported information.
- **Ambiguity Scoring:** Calculates a deterministic ambiguity score.
- **Completeness Analysis:** Evaluates project readiness across six dimensions.
- **Draft Brief Generation:** Organizes extracted requirements into a structured project brief.
- **Deliverables Checklist:** Converts requirements and missing information into actionable tasks.
- **Clarification Questions:** Generates prioritized questions for the client.
- **Brief Reconciliation:** Processes client answers, handles requirement resolution and updates, identifies unresolved information, and produces a revised brief.
- **Audit Trail:** Explains score adjustments and identifies the reasons behind missing or insufficient information.
- **Sample Projects:** Includes dental clinic, e-commerce, and fitness application examples for quick demonstrations.

## How It Works

1. **Submit:** Paste the original client request or select a sample.
2. **Extract:** AI identifies requirements and relevant project details.
3. **Verify:** Python checks source evidence and validates extracted information.
4. **Analyze:** BriefReady evaluates ambiguity and project completeness.
5. **Clarify:** Review missing information and answer targeted questions.
6. **Reconcile:** Submit answers to generate an updated project brief and revised score.

## Six Completeness Dimensions

BriefReady evaluates project readiness across:

1. Pages and Project Scope
2. Core Features
3. Content Ownership
4. Deadline
5. Definition of Done
6. Design Constraints

A higher ambiguity score indicates that more information needs clarification before work begins.

## Key Engineering Improvements

- **Deterministic Verification and Scoring:** Python independently verifies extracted evidence and evaluates completeness instead of relying entirely on AI-generated assessments.
- **Reconciliation State Tracking:** Client answers can resolve existing requirements, update them, or introduce new requirements while retaining their associated evidence.
- **Reliability and Regression Coverage:** Input validation, error handling, source evidence checks, and regression tests help protect the analysis and reconciliation workflows.

## Tech Stack

### Frontend
- React
- Vite
- JavaScript
- CSS

### Backend
- Python
- FastAPI
- Pydantic
- Pytest

### AI
- Gemma (`gemma-4-31b-it`)
- Adaption API

## Project Structure

```text
BriefReady_/
├── Backend/
│   ├── app/
│   │   ├── routes/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── samples.py
│   │   └── main.py
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
│
├── Frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── services/
│   │   │   └── api.js
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── .env.example
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10 or later
- Node.js and npm
- An Adaption API key

### 1. Clone the Repository

```bash
git clone https://github.com/itapaswini/BriefReady_.git
cd BriefReady_
```

### 2. Configure the Backend

Open a terminal:

```bash
cd Backend
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create `Backend/.env` and add your API key:

```env
ADAPTION_API_KEY=your_actual_api_key
```

Keep the actual API key private.

### 3. Start the Backend

From the `Backend` directory:

```bash
python -m uvicorn app.main:app --reload
```

Backend runs at:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 4. Configure the Frontend

Open another terminal:

```bash
cd Frontend
npm install
```

Create `Frontend/.env`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

### 5. Start the Frontend

```bash
npm run dev
```

Open the local URL displayed by Vite.

## Running Tests

From the `Backend` directory:

```bash
python -m pytest tests -v
```

Latest reported local backend regression test result:

**65 passed, 0 failed.**

## Production Build

From the `Frontend` directory:

```bash
npm run build
```

The production build is generated in the `dist/` directory.

## Deployment Configuration

The deployed application uses separate frontend and backend services.

Configure the following environment variables in the deployment platform:

**Backend**
- `ADAPTION_API_KEY`: Your private Adaption API key.

**Frontend**
- `VITE_API_BASE_URL`: The deployed backend base URL.

Do not commit actual API keys or private environment files. Frontend environment variables prefixed with `VITE_` are included in the client build, so they must never contain secrets.

## Security

- API keys and environment variables must remain private.
- Never commit `.env` files or credentials.
- Use `.env.example` to document required environment variables without exposing secret values.
- Source verification is performed independently of AI-generated requirement summaries.

## Project Status

BriefReady includes the core analysis, evidence verification, clarification, and reconciliation workflows.

The latest reported local backend regression run passed 65 tests. The frontend production build also completed successfully during development.

---

**Developed by Team Quantum Orbit**

CodeAstra India 2026 · Round 3 Finalist Project

*Clarity Before Commitment.*
