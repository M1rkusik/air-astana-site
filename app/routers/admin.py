from fastapi import APIRouter, HTTPException, Depends
from app.models import RoleUpdate
from app.repositories import user_repo, ticket_repo, flight_repo
from app.security import require_admin

router = APIRouter(prefix="/admin", tags=["Панель администратора"])


@router.get("/users")
def list_users(admin: dict = Depends(require_admin)):
    try:
        return {"users": user_repo.get_all_users()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка загрузки пользователей: " + str(exc))


@router.put("/users/{user_id}/role")
def set_user_role(user_id: int, data: RoleUpdate, admin: dict = Depends(require_admin)):
    if data.role not in ("admin", "passenger"):
        raise HTTPException(status_code=400, detail="Допустимые роли: admin или passenger")
    try:
        updated = user_repo.update_user_role(user_id, data.role)
        if not updated:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        return {"message": "Роль пользователя обновлена"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка смены роли: " + str(exc))


@router.get("/tickets")
def list_all_tickets(admin: dict = Depends(require_admin)):
    try:
        return {"tickets": ticket_repo.get_all_tickets()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка загрузки всех билетов: " + str(exc))


@router.get("/logs")
def list_logs(admin: dict = Depends(require_admin)):
    try:
        return {"logs": flight_repo.get_recent_logs(50)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка загрузки журнала аудита: " + str(exc))