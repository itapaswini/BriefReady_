# BriefReady

AI-powered client brief analysis system.

BriefReady transforms unstructured client project requests
into structured requirements, identifies missing information,
and generates clarification questions.

## Features

- AI-powered requirement extraction
- Requirement verification using Python
- Confirmed and unclear requirement classification
- Source quote verification
- Five-dimension completeness analysis
- Ambiguity scoring
- Draft project brief generation
- Deliverables checklist
- Prioritised client clarification questions
- Built-in sample requests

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
- Adaption API
- Gemma model

## Project Structure

```text
Frontend/
├── public/
│   └── logo.svg
├── src/
│   ├── components/
│   ├── services/
│   │   └── api.js
│   ├── App.jsx
│   ├── main.jsx
│   └── index.css
├── .env.example
├── index.html
├── package.json
└── vite.config.js
