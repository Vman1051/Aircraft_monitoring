from __future__ import annotations

from sqlalchemy import select, text

from src.core.security import hash_password
from src.database.connection import SessionLocal, engine
from src.database.models import User


DEFAULT_USERS = (
    {
        "username": "viewer",
        "password": "viewer123",
        "full_name": "Наблюдатель",
        "role": "viewer",
    },
    {
        "username": "engineer",
        "password": "engineer123",
        "full_name": "Инженер смены",
        "role": "operator",
    },
    {
        "username": "admin",
        "password": "admin123",
        "full_name": "Администратор",
        "role": "admin",
    },
)


def main() -> None:
    ensure_auth_schema()
    created_users = ensure_default_users()
    print(f"Auth schema is ready. Created users: {created_users}")


def ensure_auth_schema() -> None:
    User.__table__.create(bind=engine, checkfirst=True)

    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS actor_user_id INTEGER"))
        connection.execute(text("ALTER TABLE ai_explanations ADD COLUMN IF NOT EXISTS created_by_user_id INTEGER"))
        connection.execute(text("ALTER TABLE tasks ADD COLUMN IF NOT EXISTS assigned_user_id INTEGER"))
        connection.execute(text("ALTER TABLE tasks ADD COLUMN IF NOT EXISTS created_by_user_id INTEGER"))

        connection.execute(text("CREATE INDEX IF NOT EXISTS ix_audit_logs_actor_user_id ON audit_logs (actor_user_id)"))
        connection.execute(
            text("CREATE INDEX IF NOT EXISTS ix_ai_explanations_created_by_user_id ON ai_explanations (created_by_user_id)")
        )
        connection.execute(text("CREATE INDEX IF NOT EXISTS ix_tasks_assigned_user_id ON tasks (assigned_user_id)"))
        connection.execute(text("CREATE INDEX IF NOT EXISTS ix_tasks_created_by_user_id ON tasks (created_by_user_id)"))

        _add_fk_if_missing(
            connection,
            "audit_logs_actor_user_id_fkey",
            "audit_logs",
            "actor_user_id",
        )
        _add_fk_if_missing(
            connection,
            "ai_explanations_created_by_user_id_fkey",
            "ai_explanations",
            "created_by_user_id",
        )
        _add_fk_if_missing(
            connection,
            "tasks_assigned_user_id_fkey",
            "tasks",
            "assigned_user_id",
        )
        _add_fk_if_missing(
            connection,
            "tasks_created_by_user_id_fkey",
            "tasks",
            "created_by_user_id",
        )


def ensure_default_users() -> int:
    created_count = 0
    with SessionLocal() as db:
        for user_data in DEFAULT_USERS:
            existing_user = db.scalar(select(User).where(User.username == user_data["username"]))
            if existing_user is not None:
                continue

            db.add(
                User(
                    username=user_data["username"],
                    full_name=user_data["full_name"],
                    password_hash=hash_password(user_data["password"]),
                    role=user_data["role"],
                    is_active=True,
                )
            )
            created_count += 1

        db.commit()
    return created_count


def _add_fk_if_missing(connection, constraint_name: str, table_name: str, column_name: str) -> None:
    connection.execute(
        text(
            f"""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1
                    FROM pg_constraint
                    WHERE conname = '{constraint_name}'
                ) THEN
                    ALTER TABLE {table_name}
                    ADD CONSTRAINT {constraint_name}
                    FOREIGN KEY ({column_name}) REFERENCES users(user_id)
                    ON DELETE SET NULL;
                END IF;
            END $$;
            """
        )
    )


if __name__ == "__main__":
    main()
