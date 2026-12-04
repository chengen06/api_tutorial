from typing import Annotated, Literal

from fastapi import Path, Query
from pydantic import BaseModel, ConfigDict, Field

# SQLite 整數是 64 bit，超過會變成 500，所以在入口擋掉
MAX_ID = 2**63 - 1

Id = Annotated[int, Path(ge=1, le=MAX_ID)]
Page = Annotated[int, Query(ge=1, le=10_000)]
Size = Annotated[int, Query(ge=1, le=50)]


class BookingIn(BaseModel):
    # 打錯欄位名稱要報錯，不要默默忽略
    model_config = ConfigDict(extra="forbid")

    event_id: int = Field(ge=1, le=MAX_ID)
    quantity: int = Field(ge=1, le=4)


class EventOut(BaseModel):
    id: int
    name: str
    starts_at: str
    capacity: int
    remaining: int


class BookingOut(BaseModel):
    id: int
    user_id: str
    event_id: int
    quantity: int
    status: Literal["confirmed", "cancelled"]
    created_at: str


class EventPage(BaseModel):
    items: list[EventOut]
    page: int
    size: int
    total: int


class BookingPage(BaseModel):
    items: list[BookingOut]
    page: int
    size: int
    total: int


class Problem(BaseModel):
    type: str
    title: str
    status: int
    code: str
    detail: str
    errors: list[dict] | None = None
