from fastapi import APIRouter, HTTPException, Depends
from app.models import TicketPurchase
from app.repositories import ticket_repo
from app.security import get_current_user

router = APIRouter(prefix="/tickets", tags=["Билеты и чек рейса"])


@router.post("/buy")
def buy_ticket(data: TicketPurchase, current_user: dict = Depends(get_current_user)):
    try:
        receipt = ticket_repo.purchase_ticket(
            user_id=current_user["user_id"],
            flight_id=data.flight_id,
            passenger_name=data.passenger_name,
            seat_number=data.seat_number,
            ticket_class=data.ticket_class
        )
        return {"message": "Билет успешно оформлен", "receipt": receipt}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка оформления билета: " + str(exc))


@router.get("/check/{booking_code}")
def check_ticket(booking_code: str):
    try:
        ticket_info = ticket_repo.check_ticket_by_code(booking_code)
        if not ticket_info:
            raise HTTPException(status_code=404, detail="Бронь с кодом {} не найдена".format(booking_code.upper()))
        return {"valid": True, "ticket": ticket_info}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка проверки билета: " + str(exc))


@router.get("/my")
def my_tickets(current_user: dict = Depends(get_current_user)):
    try:
        tickets = ticket_repo.get_tickets_by_user(current_user["user_id"])
        return {"tickets": tickets}
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка получения билетов: " + str(exc))

@router.get("/occupied/{flight_id}")
def occupied_seats(flight_id: int):
    try:
        seats = ticket_repo.get_occupied_seats(flight_id)
        return {"flight_id": flight_id, "occupied_seats": seats}
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка проверки занятых мест: " + str(exc))