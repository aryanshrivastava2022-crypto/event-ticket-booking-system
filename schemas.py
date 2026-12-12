from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict

class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    model_config = ConfigDict(from_attributes=True)

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

class EventIn(BaseModel):
    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime
    ticket_price: float = Field(ge=0)
    seats_available: int = Field(ge=0)

class EventOut(EventIn):
    id: int
    model_config = ConfigDict(from_attributes=True)

class BookIn(BaseModel):
    tickets: int = Field(ge=1)

class BookingOut(BaseModel):
    id: int
    user_id: int
    event_id: int
    tickets: int
    total_price: float
    booked_at: datetime
    status: str
    model_config = ConfigDict(from_attributes=True)

class AddSeatsIn(BaseModel):
    seats: int = Field(gt=0)
