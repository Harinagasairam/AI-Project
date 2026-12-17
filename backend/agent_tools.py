"""Safe, predefined tools that the LLM may request.

The model never runs SQL directly. It can only request these functions,
and Python validates their arguments and executes the database queries.
"""
from sqlalchemy.orm import Session
from models import Customer, Order, Approval

def get_customer(db: Session, customer_id: int):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        return {"found": False, "message": f"No customer with ID {customer_id}."}
    return {"found": True, "id": customer.id, "name": customer.name, "email": customer.email}

def find_customer_by_name(db: Session, name: str):
    matches = db.query(Customer).filter(Customer.name.ilike(f"%{name}%")).limit(10).all()
    return [
        {"id": c.id, "name": c.name, "email": c.email}
        for c in matches
    ]

def get_pending_orders(db: Session, customer_id: int):
    orders = (
        db.query(Order)
        .filter(Order.customer_id == customer_id, Order.status.ilike("pending"))
        .all()
    )
    return [
        {"id": o.id, "customer_id": o.customer_id, "product": o.product, "status": o.status}
        for o in orders
    ]

def prepare_followup_email(db: Session, order_id: int):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        return {"created": False, "message": f"No order with ID {order_id}."}

    customer = db.query(Customer).filter(Customer.id == order.customer_id).first()
    if not customer:
        return {"created": False, "message": "The customer for this order was not found."}

    subject = f"Update regarding your {order.product} order"
    body = (
        f"Hello {customer.name},\\n\\n"
        f"We are following up regarding your {order.product} order "
        f"(order #{order.id}), which is currently marked as {order.status}. "
        "Please let us know if you need any assistance.\\n\\n"
        "Regards,\\nCustomer Support Team"
    )
    approval = Approval(
        customer_id=customer.id,
        order_id=order.id,
        recipient=customer.email,
        subject=subject,
        body=body,
        status="Pending"
    )
    db.add(approval)
    db.commit()
    db.refresh(approval)

    return {
        "created": True,
        "approval_id": approval.id,
        "recipient": approval.recipient,
        "subject": approval.subject,
        "body": approval.body,
        "status": approval.status,
        "note": "Draft saved for human approval. It has NOT been sent."
    }
