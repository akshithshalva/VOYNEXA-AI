from datetime import date
from pydantic import BaseModel, Field, field_validator
from typing import Literal

class TripRequest(BaseModel):
    request: str = Field(min_length=8, max_length=2000)
    origin: str = Field(default="Hyderabad", min_length=2, max_length=100)
    destination: str = Field(default="Goa", min_length=2, max_length=100)
    departure_date: date | None = None
    days: int = Field(default=5, ge=1, le=30)
    travelers: int = Field(default=2, ge=1, le=9)
    budget: float = Field(default=30000, gt=0, le=100000000)
    currency: Literal["INR"] = "INR"
    travel_month: int = Field(default=12, ge=1, le=12)
    hotel_rooms: int = Field(default=1, ge=1, le=9)
    adults: int = Field(default=2, ge=1, le=9)
    cabin_class: Literal["economy", "premium_economy", "business", "first"] = "economy"
    interests: list[str] = Field(default_factory=lambda: ["sightseeing", "food"], max_length=12)

    @field_validator("departure_date")
    @classmethod
    def departure_must_be_future(cls, value):
        if value is not None and value < date.today():
            raise ValueError("Departure date must be today or later")
        return value

    @field_validator("origin", "destination")
    @classmethod
    def non_empty_city(cls, value):
        if not value.strip():
            raise ValueError("City cannot be empty")
        return value.strip()

class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=4000)
    trip_id: int | None = None
    context: dict = Field(default_factory=dict)
    history: list[dict] = Field(default_factory=list, max_length=20)
