# BriefReady

### Clarity Before Commitment.

**Live Application:** [https://briefready-2-kpqq.onrender.com](https://briefready-2-kpqq.onrender.com)
**Backend Health:** [https://briefready-1-n0i9.onrender.com/health](https://briefready-1-n0i9.onrender.com/health)

BriefReady is an AI-powered client brief analysis tool that transforms unstructured project requests into structured, evidence-backed requirements.

It identifies ambiguity, highlights missing project information, generates targeted clarification questions, and produces a revised project brief after client answers are submitted.

**Core principle: AI proposes. Python verifies.**

---

## The Problem

Client requests often contain incomplete requirements, vague expectations, and conflicting responsibilities.

Starting development without resolving these gaps can lead to scope creep, misunderstandings, and avoidable rework.

BriefReady helps identify these issues before project work begins.

## Features

- **Requirement Extraction:** Extracts deliverables, features, constraints, deadlines, and responsibilities.
- **Evidence Verification:** Checks extracted requirements against the original client request using source quotes.
- **Requirement Classification:** Distinguishes confirmed requirements from unclear or unsupported information.
- **Ambiguity Scoring:** Calculates a deterministic ambiguity score.
- **Completeness Analysis:** Evaluates five dimensions of project readiness.
- **Draft Brief Generation:** Organizes extracted requirements into a structured project brief.
- **Deliverables Checklist:** Converts requirements and missing information into actionable tasks.
- **Clarification Questions:** Generates prioritized questions for the client.
- **Brief Reconciliation:** Processes client answers, identifies conflicting information, and generates a revised brief.
- **Sample Projects:** Includes sample requests for quick demonstrations.

## How It Works

1. **Submit:** Paste the original client request.
2. **Extract:** The AI identifies requirements and relevant project details.
3. **Verify:** Python checks source evidence and validates extracted information.
4. **Analyze:** BriefReady evaluates ambiguity and project completeness.
5. **Clarify:** Review missing information and answer targeted questions.
6. **Reconcile:** Submit answers to generate an updated project brief.

## Five Completeness Dimensions

BriefReady evaluates project readiness across:

1. Pages and Project Scope
2. Core Features
3. Content Ownership
4. Deadline
5. Definition of Done

A higher ambiguity score indicates that more information needs clarification before work begins.

## Tech Stack

### Frontend

- React
- Vite
- Tailwind CSS
- JavaScript

### Backend

- Python
- FastAPI
- Pydantic
- Pytest

### AI

- Gemma model
- Adaption API

## Project Structure

```text
BriefReady/
├── Backend/
│   ├── app/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
│
├── Frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── api.js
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
- An API key for the configured AI provider

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd BriefReady
```

### 2. Configure the backend

```bash
cd Backend
```

Create and activate a virtual environment:

```bash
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

Create your `.env` file using `.env.example` as a reference and add your AI provider API key.

### 3. Start the backend

From the `Backend` directory:

```bash
python -m uvicorn app.main:app --reload
```

Backend runs at:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 4. Configure the frontend

Open another terminal:

```bash
cd Frontend
npm install
```

Create the frontend `.env` file using `.env.example` as a reference. Configure the backend API URL according to the variable used in `Frontend/src/api.js`.

### 5. Start the frontend

```bash
npm run dev
```

Open the local URL displayed by Vite.

## Running Tests

From the `Backend` directory:

```bash
python -m pytest tests -v
```

Latest backend regression test result:

**60 passed, 0 failed.**

## Production Build

From the `Frontend` directory:

```bash
npm run build
```

The production build is generated in the `dist/` directory.

## Security

- API keys and environment variables must remain private.
- Never commit `.env` files or credentials.
- Use `.env.example` to document required environment variables without exposing secret values.
- Source verification is performed independently of AI-generated requirement summaries.

## Project Status

BriefReady includes the core analysis, verification, clarification, and reconciliation workflow.

The backend regression suite reports 60 passed, 0 failed. The frontend production build has also been successfully executed during development.

## License

---

**Developed by Team Quantum Orbit**  
**CodeAstra India 2026 · Round 3 Finalist Project**

*Clarity Before Commitment.*
