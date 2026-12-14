from app.database import get_connection
from app.security import hash_password


def create_user(username: str, full_name: str, password: str, role: str = "passenger") -> dict:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        pw_hash = hash_password(password)
        cursor.execute(
            "INSERT INTO users (username, full_name, password_hash, role) "
            "VALUES (%s, %s, %s, %s) "
            "RETURNING users.id, users.username, users.full_name, users.role, users.created_at;",
            (username.strip(), full_name.strip(), pw_hash, role)
        )
        user = cursor.fetchone()
        conn.commit()
        return dict(user)
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def get_user_by_username(username: str) -> dict:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT users.id, users.username, users.full_name, users.password_hash, users.role "
            "FROM users WHERE users.username = %s;",
            (username.strip(),)
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def get_all_users() -> list:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT users.id, users.username, users.full_name, users.role, users.created_at "
            "FROM users ORDER BY users.id ASC;"
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def update_user_role(user_id: int, new_role: str) -> bool:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET role = %s WHERE users.id = %s;",
            (new_role, user_id)
        )
        updated = cursor.rowcount > 0
        conn.commit()
        return updated
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()