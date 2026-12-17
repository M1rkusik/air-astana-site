from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from app.models import FlightCreate, StatusUpdate, NavigationEvent
from app.repositories import flight_repo
from app.services import analytics_service, aviation_sync
from app.security import require_admin

router = APIRouter(tags=["Рейсы и аналитика"])


@router.get("/flights")
def list_flights(
    flight_id: Optional[int] = None,
    search: Optional[str] = None,
    status: Optional[str] = None,
    flight_date: Optional[str] = None,
    min_pax: Optional[int] = None,
    max_pax: Optional[int] = None,
    sort_by: str = "time_asc"
):
    try:
        flights = flight_repo.get_filtered_flights(
            flight_id, search, status, flight_date, min_pax, max_pax, sort_by
        )
        return {
            "airline": "Air Astana OCC",
            "total_flights": len(flights),
            "total_passengers": analytics_service.total_passengers(flights),
            "delayed_count": len(analytics_service.filter_delayed_flights(flights)),
            "average_load": analytics_service.average_load_factor(flights),
            "summaries": analytics_service.format_flight_summaries(flights),
            "flights": flights
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка загрузки расписания: " + str(exc))


@router.get("/flights/export")
def export_flights_csv(
    search: Optional[str] = None,
    status: Optional[str] = None,
    flight_date: Optional[str] = None,
    min_pax: Optional[int] = None,
    max_pax: Optional[int] = None,
    sort_by: str = "time_asc"
):
    try:
        flights = flight_repo.get_filtered_flights(
            None, search, status, flight_date, min_pax, max_pax, sort_by
        )
        lines = ["ID,Flight Code,Aircraft,Route,Departure Time,Status,Passengers"]
        for row in flights:
            lines.append("{},{},{},{},{},{},{}".format(
                row["id"], row["flight_code"], row["aircraft"],
                row["route"], row["departure_time"], row["status"], row["passengers"]
            ))
        csv_content = "\n".join(lines)
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=air_astana_schedule.csv"}
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка экспорта CSV: " + str(exc))


@router.post("/flights")
def create_flight(data: FlightCreate, admin: dict = Depends(require_admin)):
    try:
        created = flight_repo.upsert_flight(
            data.flight_code, data.aircraft, data.route,
            data.departure_time, data.status, data.passengers
        )
        return {"message": "Рейс сохранён", "flight": created}
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка сохранения рейса: " + str(exc))


@router.put("/flights/{flight_id}/status")
def change_status(flight_id: int, data: StatusUpdate, admin: dict = Depends(require_admin)):
    try:
        updated = flight_repo.update_flight_status(flight_id, data.status)
        if not updated:
            raise HTTPException(status_code=404, detail="Рейс с указанным ID не найден")
        return {"message": "Статус обновлён"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка обновления статуса: " + str(exc))


@router.delete("/flights/{flight_id}")
def remove_flight(flight_id: int, admin: dict = Depends(require_admin)):
    try:
        deleted = flight_repo.delete_flight(flight_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Рейс с указанным ID не найден")
        return {"message": "Рейс удалён"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка удаления рейса: " + str(exc))


@router.post("/flights/sync")
def sync_external_flights(admin: dict = Depends(require_admin)):
    try:
        count = aviation_sync.sync_kc_flights()
        return {"message": "Синхронизировано рейсов: " + str(count), "synced_count": count}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.post("/logs/navigation")
def log_navigation(event: NavigationEvent):
    try:
        flight_repo.insert_navigation_log(event.event_type, event.from_page, event.to_target)
        return {"status": "logged"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка записи лога: " + str(exc))

@router.get("/fleet")
def list_fleet():
    conn = None
    cursor = None
    try:
        conn = flight_repo.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT fleet.id, fleet.model, fleet.badge, fleet.image_path, "
            "fleet.pax_capacity, fleet.flight_range, fleet.key_route, fleet.engines "
            "FROM fleet ORDER BY fleet.id ASC;"
        )
        rows = [dict(row) for row in cursor.fetchall()]
        return {"fleet": rows}
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка загрузки флота: " + str(exc))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()