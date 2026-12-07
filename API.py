import logging
import random
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel
import requests
import database
import analitics
from datetime import date

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("air_astana_occ")

AVIATIONSTACK_KEY = "c289dd3a2180003917e88b500569cf77"

app = FastAPI(title="Air Astana OCC API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class FlightCreate(BaseModel):
    flight_code: str
    aircraft: str
    departure_time: str
    route: str
    status: str
    passengers: int


class StatusUpdate(BaseModel):
    status: str

class NavigationEvent(BaseModel):
    event_type: str
    from_page: str
    to_target: str


def sync_from_aviationstack():
    url = "http://api.aviationstack.com/v1/flights"
    params = {
        "access_key": AVIATIONSTACK_KEY,
        "airline_iata": "KC",
        "limit": 100
    }

    response = requests.get(url, params=params, timeout=15)
    payload = response.json()

    if "error" in payload:
        raise RuntimeError(payload["error"].get("message", "Ошибка Aviationstack"))

    records = payload.get("data") or []
    database.clear_flights()

    synced = 0
    status_map = {
        "scheduled": "On Time",
        "active": "In Flight",
        "landed": "Landed",
        "cancelled": "Cancelled",
        "incident": "Delayed",
        "diverted": "Delayed"
    }

    for item in records:
        flight_info = item.get("flight") or {}
        dep_info = item.get("departure") or {}
        arr_info = item.get("arrival") or {}
        aircraft_info = item.get("aircraft") or {}

        code = flight_info.get("iata")
        if not code:
            continue

        dep_iata = dep_info.get("iata") or "NQZ"
        arr_iata = arr_info.get("iata") or "ALA"
        route = dep_iata + " - " + arr_iata

        raw_scheduled = dep_info.get("scheduled") or ""
        if len(raw_scheduled) >= 16:
            departure_time = raw_scheduled[:10] + " " + raw_scheduled[11:16]
        else:
            departure_time = (item.get("flight_date") or date.today().isoformat()) + " 00:00"

        aircraft = aircraft_info.get("icao") or "Airbus A321neo"

        raw_status = (item.get("flight_status") or "scheduled").lower()
        delay_minutes = dep_info.get("delay") or 0
        if delay_minutes and int(delay_minutes) > 15:
            status = "Delayed"
        else:
            status = status_map.get(raw_status, "On Time")

        passengers = random.randint(135, 182)
        database.upsert_flight(code, aircraft, route, departure_time, status, passengers)
        synced += 1

    return synced

@app.on_event("startup")
def on_startup():
    database.init_db()

@app.get("/fleet")
def read_fleet():
    fleet_list = database.get_all_fleet()
    return {
        "airline": "Air Astana",
        "total_models": len(fleet_list),
        "fleet": fleet_list
    }


@app.get("/flights")
def read_flights(
    flight_id: int = Query(default=None),
    search: str = Query(default=None),
    status: str = Query(default=None),
    flight_date: str = Query(default=None),
    min_pax: int = Query(default=None),
    max_pax: int = Query(default=None),
    sort_by: str = Query(default="time_asc")
):
    flights = database.get_filtered_flights(
        flight_id=flight_id,
        search=search,
        status=status,
        flight_date=flight_date,
        min_pax=min_pax,
        max_pax=max_pax,
        sort_by=sort_by
    )
    
    return {
       "airline": "Air Astana OCC",
        "total_flights": len(flights),
        "total_passengers": analitics.total_passengers(flights),
        "delayed_count": len(analitics.filter_delayed_flights(flights)),
        "average_load": analitics.average_load_factor(flights),
        "summaries": analitics.format_flight_summaries(flights),
        "flights": flights
    }

@app.get("/flights/export")
def export_flights_csv(
    flight_id: int = Query(default=None),
    search: str = Query(default=None),
    status: str = Query(default=None),
    flight_date: str = Query(default=None),
    min_pax: int = Query(default=None),
    max_pax: int = Query(default=None),
    sort_by: str = Query(default="time_asc")
):
    flights = database.get_filtered_flights(
        flight_id=flight_id,
        search=search,
        status=status,
        flight_date=flight_date,
        min_pax=min_pax,
        max_pax=max_pax,
        sort_by=sort_by
    )
    lines = ["ID,Flight Code,Aircraft,Route,Departure Time,Passengers,Status"]
    for f in flights:
        row_values = [
            str(f["id"]),
            str(f["flight_code"]),
            str(f["aircraft"]),
            str(f["route"]),
            str(f["departure_time"]),
            str(f["passengers"]),
            str(f["status"])
        ]
        lines.append(",".join(row_values))

    csv_text = "\n".join(lines)
    logger.info("[EXPORT] Выгружен CSV-отчёт (" + str(len(flights)) + " рейсов)")
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=air_astana_schedule.csv"}
    )

@app.post("/flights/sync")
def trigger_sync():
    try:
        count = sync_from_aviationstack()
        return {"message": "Синхронизировано с Aviationstack", "synced": count}
    except Exception as e:
        logger.error("[SYNC ERROR] " + str(e))
        raise HTTPException(status_code=502, detail=str(e))


@app.post("/flights")
def create_flight(flight: FlightCreate):
    database.upsert_flight(
        flight.flight_code,
        flight.aircraft,
        flight.route,
        flight.departure_time,
        flight.status,
        flight.passengers
    )
    logger.info("[FLIGHT CREATE] Добавлен/обновлён рейс " + flight.flight_code + " (" + flight.route + ")")
    return {"message": "Рейс сохранен"}



@app.put("/flights/{flight_id}/status")
def change_status(flight_id: int, data: StatusUpdate):
    ok = database.update_flight_status(flight_id, data.status)
    if not ok:
        raise HTTPException(status_code=404, detail="Рейс не найден")
    logger.info("[STATUS UPDATE] Рейс ID=" +str(flight_id) + "->" + data.status)
    return {"message": "Статус обновлен"}


@app.delete("/flights/{flight_id}")
def remove_flight(flight_id: int):
    ok = database.delete_flight(flight_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Рейс не найден")
    logger.info("[FLIGHT DELETE] Рейс удален ID = " +str(flight_id))
    return {"message": "Рейс удален"}


@app.post("/logs/navigation")
def log_navigation(event: NavigationEvent):
    database.insert_navigation_log(event.event_type, event.from_page, event.to_target)
    logger.info("[NAV LOG] [" + event.event_type + "] Стр: " + event.from_page + " ---> Куда: " + event.to_target)
    return {"status": "logged"}


@app.get("/logs/navigation")
def read_navigation_logs(limit: int = Query(default=25)):
    logs = database.get_recent_navigation_logs(limit=limit)
    return {"logs": logs}

