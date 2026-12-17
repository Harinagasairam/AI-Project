from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from dotenv import load_dotenv

import models
import schemas
from database import Base, engine, get_db
from agent import ask_agent

load_dotenv()
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Enterprise AI Task Assistant",
    description="A demo AI assistant with customer/order tools and human approval.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"message": "Enterprise AI Task Assistant backend is running"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/customers", response_model=schemas.CustomerOut)
def create_customer(payload: schemas.CustomerCreate, db: Session = Depends(get_db)):
    existing = db.query(models.Customer).filter(models.Customer.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already exists")
    customer = models.Customer(name=payload.name, email=payload.email)
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer

@app.get("/customers", response_model=list[schemas.CustomerOut])
def list_customers(db: Session = Depends(get_db)):
    return db.query(models.Customer).order_by(models.Customer.id.desc()).all()

@app.post("/orders", response_model=schemas.OrderOut)
def create_order(payload: schemas.OrderCreate, db: Session = Depends(get_db)):
    customer = db.query(models.Customer).filter(models.Customer.id == payload.customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    order = models.Order(
        customer_id=payload.customer_id,
        product=payload.product,
        status=payload.status
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order

@app.get("/orders", response_model=list[schemas.OrderOut])
def list_orders(db: Session = Depends(get_db)):
    return db.query(models.Order).order_by(models.Order.id.desc()).all()

@app.get("/orders/pending", response_model=list[schemas.OrderOut])
def list_pending_orders(db: Session = Depends(get_db)):
    return db.query(models.Order).filter(models.Order.status.ilike("pending")).all()

@app.post("/chat")
def chat(payload: schemas.ChatRequest, db: Session = Depends(get_db)):
    try:
        return ask_agent(db, payload.message)
    except Exception as exc:
        # Do not expose secrets or internal stack traces to the client.
        print(f"Agent error: {exc}")
        raise HTTPException(status_code=500, detail="The assistant encountered an error.")

@app.get("/approvals")
def list_approvals(db: Session = Depends(get_db)):
    approvals = db.query(models.Approval).order_by(models.Approval.created_at.desc()).all()
    return [
        {
            "id": a.id,
            "customer_id": a.customer_id,
            "order_id": a.order_id,
            "recipient": a.recipient,
            "subject": a.subject,
            "body": a.body,
            "status": a.status,
            "created_at": a.created_at.isoformat()
        }
        for a in approvals
    ]

@app.post("/approvals/{approval_id}")
def decide_approval(
    approval_id: int,
    payload: schemas.ApprovalDecision,
    db: Session = Depends(get_db)
):
    decision = payload.decision.lower()
    if decision not in {"approved", "rejected"}:
        raise HTTPException(status_code=400, detail="Decision must be approved or rejected")

    approval = db.query(models.Approval).filter(models.Approval.id == approval_id).first()
    if not approval:
        raise HTTPException(status_code=404, detail="Approval not found")
    if approval.status != "Pending":
        raise HTTPException(status_code=400, detail="This approval has already been reviewed")

    approval.status = decision.capitalize()
    db.commit()
    db.refresh(approval)

    return {
        "id": approval.id,
        "status": approval.status,
        "message": f"Draft {decision}. No email was sent by this demo."
    }
