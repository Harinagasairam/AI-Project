"""Add sample customers and orders. Run: python seed.py"""
from database import Base, engine, SessionLocal
from models import Customer, Order

Base.metadata.create_all(bind=engine)
db = SessionLocal()

try:
    if db.query(Customer).count() == 0:
        hari = Customer(name="Hari", email="hari@example.com")
        ravi = Customer(name="Ravi", email="ravi@example.com")
        db.add_all([hari, ravi])
        db.commit()
        db.refresh(hari)
        db.refresh(ravi)
        db.add_all([
            Order(customer_id=hari.id, product="Laptop", status="Pending"),
            Order(customer_id=hari.id, product="Mouse", status="Delivered"),
            Order(customer_id=ravi.id, product="Keyboard", status="Pending"),
        ])
        db.commit()
        print("Sample data inserted.")
    else:
        print("Customers already exist; no sample data added.")
finally:
    db.close()
