# Enterprise AI Task Assistant

A learning project demonstrating a Python/FastAPI backend, SQLite database,
React frontend, LLM tool calling, and human approval for email drafts.

## Features
- Customer and order management
- SQLite persistence through SQLAlchemy
- OpenAI tool calling for customer lookup, pending-order lookup, and email drafts
- Human approval/rejection of drafts
- Tool execution logs displayed in the React interface

## Requirements
- Python 3.11+
- Node.js LTS
- An OpenAI API key for AI chat features

## Backend setup (Terminal 1)
```bash
cd backend
python -m venv venv
venv\\Scripts\\activate
pip install -r requirements.txt
copy .env.example .env
```
Edit `backend/.env` and add your API key. Do not commit this file.
Then run:
```bash
python seed.py
uvicorn main:app --reload
```
API docs: http://127.0.0.1:8000/docs

## Frontend setup (Terminal 2)
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

## Example prompts
- Find customer Hari and check his pending orders.
- Prepare a follow-up email for order 1.
- Find customer Ravi.

## Safety notes
- The LLM can only call predefined tools; it cannot execute arbitrary SQL.
- Email drafts are saved for human approval.
- Approving a draft records the decision; this demo does not send email.
- Use synthetic data only. Add authentication, authorization, rate limits,
  stronger validation, and audit controls before any real deployment.
