from pydantic import BaseModel, Field
from typing import Optional


class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    full_name: str = Field(..., min_length=2, max_length=100)
    password: str = Field(..., min_length=4, max_length=100)


class UserLogin(BaseModel):
    username: str
    password: str


class RoleUpdate(BaseModel):
    role: str


class FlightCreate(BaseModel):
    flight_code: str = Field(..., min_length=3, max_length=20)
    aircraft: str = Field(..., min_length=2, max_length=100)
    route: str = Field(..., min_length=3, max_length=100)
    departure_time: str
    status: str = "Scheduled"
    passengers: int = Field(default=0, ge=0, le=300)


class StatusUpdate(BaseModel):
    status: str


class TicketPurchase(BaseModel):
    flight_id: int
    passenger_name: str = Field(..., min_length=2, max_length=100)
    seat_number: str = Field(..., min_length=2, max_length=10)
    ticket_class: str = "Economy"


class NavigationEvent(BaseModel):
    event_type: str
    from_page: str
    to_target: str