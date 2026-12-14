from fastapi import APIRouter, HTTPException, Depends
from psycopg2 import IntegrityError
from app.models import UserRegister, UserLogin
from app.repositories import user_repo
from app.security import verify_password, create_access_token, get_current_user

router = APIRouter(prefix="/auth", tags=["Авторизация"])


@router.post("/register")
def register(data: UserRegister):
    try:
        user = user_repo.create_user(data.username, data.full_name, data.password, role="passenger")
        token = create_access_token(user["id"], user["username"], user["role"])
        return {"message": "Регистрация успешна", "token": token, "user": user}
    except IntegrityError:
        raise HTTPException(status_code=400, detail="Пользователь с таким логином уже существует")
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка при регистрации: " + str(exc))


@router.post("/login")
def login(data: UserLogin):
    try:
        user = user_repo.get_user_by_username(data.username)
        if not user or not verify_password(data.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Неверный логин или пароль")

        token = create_access_token(user["id"], user["username"], user["role"])
        return {
            "message": "Вход выполнен",
            "token": token,
            "user": {
                "id": user["id"],
                "username": user["username"],
                "full_name": user["full_name"],
                "role": user["role"]
            }
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Ошибка при входе: " + str(exc))


@router.get("/me")
def get_me(current_user: dict = Depends(get_current_user)):
    return {"user": current_user}