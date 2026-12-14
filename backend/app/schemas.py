from typing import Any, Literal
from pydantic import BaseModel, Field


class BaselineChatRequest(BaseModel):
    question: str = Field(..., min_length=1)


class OptimizedChatRequest(BaseModel):
    question: str = Field(..., min_length=1)
    country: Literal["IN", "AE"] = "IN"


class ChatResponse(BaseModel):
    question: str
    answer: str
    route_used: str
    retrieved_ids: list[str] = Field(default_factory=list)
    input_tokens: int
    output_tokens: int
    latency_s: float
    cost_inr: float
    country: str | None = None


class OrderOut(BaseModel):
    order_id: str
    customer_phone: str
    customer_name: str
    created_at: str
    status: str
    courier: str | None = None
    awb: str | None = None
    pincode: str
    items: str
    total: float
    is_delayed: bool = False
    days_since_order: int = 0


class OrderSearchResponse(BaseModel):
    query: str
    detected_type: Literal["order_id", "phone", "awb"]
    customer_phone: str | None = None
    customer_name: str | None = None
    open_ticket_count: int = 0
    is_multi_ticket: bool = False
    orders: list[OrderOut] = Field(default_factory=list)


class DelayedOrdersResponse(BaseModel):
    today: str
    count: int
    orders: list[OrderOut]


class MultiTicketCustomer(BaseModel):
    customer_phone: str
    customer_name: str | None = None
    open_ticket_count: int
    ticket_ids: list[str]


class MultiTicketResponse(BaseModel):
    count: int
    customers: list[MultiTicketCustomer]


class TicketOut(BaseModel):
    ticket_id: str
    customer_phone: str
    customer_name: str | None = None
    created_at: str
    channel: str
    message: str
    status: str
    reply_draft: str = ""
    suggested_reply: str = ""
    latest_order: OrderOut | None = None
    is_delayed: bool = False
    open_ticket_count: int = 0
    is_multi_ticket: bool = False


class TicketsResponse(BaseModel):
    status: str
    count: int
    multi_ticket_customers_count: int
    tickets: list[TicketOut]


class TicketDraftUpdate(BaseModel):
    reply_draft: str


class EvalScoreRequest(BaseModel):
    question_id: int = Field(..., ge=1, le=15)
    version: Literal["baseline", "optimized"]
    good: bool


class EvalSummaryResponse(BaseModel):
    has_results: bool
    summary: dict[str, Any] | None = None
    results_scored: list[dict[str, Any]] = Field(default_factory=list)
    expected: dict[str, str] = Field(default_factory=dict)
