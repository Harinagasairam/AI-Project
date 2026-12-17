from pydantic import BaseModel, ConfigDict, EmailStr, Field

class CustomerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=255)

class CustomerOut(BaseModel):
    id: int
    name: str
    email: str
    model_config = ConfigDict(from_attributes=True)

class OrderCreate(BaseModel):
    customer_id: int
    product: str = Field(min_length=1, max_length=160)
    status: str = "Pending"

class OrderOut(BaseModel):
    id: int
    customer_id: int
    product: str
    status: str
    model_config = ConfigDict(from_attributes=True)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)

class ApprovalDecision(BaseModel):
    decision: str
