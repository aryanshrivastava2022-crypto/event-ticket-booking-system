from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.database import Base, engine, get_db
from app import models, schemas
from app.security import hash_password, verify_password, create_access_token, decode_token

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Event Ticket Booking API", version="1.0.0")
bearer = HTTPBearer(auto_error=False)

def current_user(credentials=Depends(bearer), db: Session=Depends(get_db)):
    if not credentials:
        raise HTTPException(status_code=401, detail="Authentication required")
    payload = decode_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.query(models.User).filter(models.User.id == int(payload["sub"])).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def admin_user(user=Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/auth/register", response_model=schemas.UserOut, status_code=201)
def register(data: schemas.RegisterIn, db: Session=Depends(get_db)):
    if db.query(models.User).filter(models.User.email == data.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    user = models.User(name=data.name, email=data.email, password_hash=hash_password(data.password))
    db.add(user); db.commit(); db.refresh(user)
    return user

@app.post("/api/auth/login", response_model=schemas.TokenOut)
def login(data: schemas.LoginIn, db: Session=Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == data.email).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {"access_token": create_access_token(user.id, user.role)}

@app.post("/api/events", response_model=schemas.EventOut, status_code=201)
def create_event(data: schemas.EventIn, db: Session=Depends(get_db), _=Depends(admin_user)):
    if db.query(models.Event).filter(models.Event.code == data.code).first():
        raise HTTPException(status_code=409, detail="Event code already exists")
    event = models.Event(**data.model_dump())
    db.add(event); db.commit(); db.refresh(event)
    return event

@app.get("/api/events", response_model=list[schemas.EventOut])
def list_events(db: Session=Depends(get_db), _=Depends(current_user)):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    return db.query(models.Event).filter(models.Event.starts_at >= now).order_by(models.Event.starts_at).all()

@app.get("/api/events/search", response_model=list[schemas.EventOut])
def search_events(name: str|None=None, venue: str|None=None, category: str|None=None,
                  min_price: float|None=Query(default=None, ge=0),
                  max_price: float|None=Query(default=None, ge=0),
                  from_date: datetime|None=None, to_date: datetime|None=None,
                  db: Session=Depends(get_db), _=Depends(current_user)):
    q = db.query(models.Event)
    if name: q=q.filter(models.Event.name.ilike(f"%{name}%"))
    if venue: q=q.filter(models.Event.venue.ilike(f"%{venue}%"))
    if category: q=q.filter(models.Event.category.ilike(f"%{category}%"))
    if min_price is not None: q=q.filter(models.Event.ticket_price >= min_price)
    if max_price is not None: q=q.filter(models.Event.ticket_price <= max_price)
    if from_date: q=q.filter(models.Event.starts_at >= from_date)
    if to_date: q=q.filter(models.Event.starts_at <= to_date)
    return q.order_by(models.Event.starts_at).all()

@app.put("/api/events/{event_id}", response_model=schemas.EventOut)
def update_event(event_id: int, data: schemas.EventIn, db: Session=Depends(get_db), _=Depends(admin_user)):
    event=db.query(models.Event).filter(models.Event.id == event_id).first()
    if not event: raise HTTPException(status_code=404, detail="Event not found")
    duplicate=db.query(models.Event).filter(models.Event.code == data.code, models.Event.id != event_id).first()
    if duplicate: raise HTTPException(status_code=409, detail="Event code already exists")
    for key,value in data.model_dump().items(): setattr(event,key,value)
    db.commit(); db.refresh(event); return event

@app.delete("/api/events/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session=Depends(get_db), _=Depends(admin_user)):
    event=db.query(models.Event).filter(models.Event.id == event_id).first()
    if not event: raise HTTPException(status_code=404, detail="Event not found")
    db.delete(event); db.commit()

@app.post("/api/events/{event_id}/add-seats", response_model=schemas.EventOut)
def add_seats(event_id: int, data: schemas.AddSeatsIn, db: Session=Depends(get_db), _=Depends(admin_user)):
    event=db.query(models.Event).filter(models.Event.id == event_id).first()
    if not event: raise HTTPException(status_code=404, detail="Event not found")
    event.seats_available += data.seats
    db.commit(); db.refresh(event); return event

@app.post("/api/events/{event_id}/book", response_model=schemas.BookingOut, status_code=201)
def book(event_id: int, data: schemas.BookIn, db: Session=Depends(get_db), user=Depends(current_user)):
    event=db.query(models.Event).filter(models.Event.id == event_id).with_for_update().first()
    if not event: raise HTTPException(status_code=404, detail="Event not found")
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    if event.starts_at <= now: raise HTTPException(status_code=400, detail="Past events cannot be booked")
    if data.tickets > event.seats_available: raise HTTPException(status_code=400, detail="Not enough seats available")
    event.seats_available -= data.tickets
    booking=models.Booking(user_id=user.id,event_id=event.id,tickets=data.tickets,
        total_price=event.ticket_price*data.tickets,booked_at=now,status="confirmed")
    db.add(booking); db.commit(); db.refresh(booking); return booking

@app.get("/api/bookings/me", response_model=list[schemas.BookingOut])
def my_bookings(db: Session=Depends(get_db), user=Depends(current_user)):
    return db.query(models.Booking).filter(models.Booking.user_id == user.id).order_by(models.Booking.booked_at.desc()).all()

@app.post("/api/bookings/{booking_id}/cancel", response_model=schemas.BookingOut)
def cancel_booking(booking_id: int, db: Session=Depends(get_db), user=Depends(current_user)):
    booking=db.query(models.Booking).filter(models.Booking.id == booking_id).first()
    if not booking: raise HTTPException(status_code=404, detail="Booking not found")
    if booking.user_id != user.id: raise HTTPException(status_code=403, detail="You cannot cancel another user's booking")
    if booking.status == "cancelled": raise HTTPException(status_code=400, detail="Booking already cancelled")
    event=db.query(models.Event).filter(models.Event.id == booking.event_id).first()
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    if event.starts_at <= now: raise HTTPException(status_code=400, detail="Cancellation is closed after event starts")
    booking.status="cancelled"; event.seats_available += booking.tickets
    db.commit(); db.refresh(booking); return booking
