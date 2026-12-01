from __future__ import annotations

from typing import Any

import allure

from service.database import DatabaseClient
from service.logger import logger


class UserDbFactory:
    def __init__(self, db: DatabaseClient) -> None:
        self.db = db

    @allure.step("DB造数: 插入用户")
    def insert_user(self, name: str, email: str) -> dict[str, Any]:
        # Django auth_user：username 唯一；name 映射到 username
        self.db.execute(
            "INSERT INTO auth_user (password, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined) "
            "VALUES (%s, 0, %s, '', '', %s, 0, 1, NOW(6))",
            ("!", name, email),
        )
        row = self.db.fetch_one(
            "SELECT * FROM auth_user WHERE email=%s ORDER BY id DESC LIMIT 1",
            (email,),
        )
        logger.info(f"Inserted user via DB: {row}")
        return row or {"username": name, "email": email}

    @allure.step("DB造数: 按邮箱删除用户")
    def delete_user_by_email(self, email: str) -> int:
        # AITF 使用 Django auth_user；关联表 FK 为 NO ACTION，需先清再删
        rows = self.db.fetch_all("SELECT id FROM auth_user WHERE email=%s", (email,))
        if not rows:
            return 0
        user_ids = tuple(row["id"] for row in rows)
        placeholders = ",".join(["%s"] * len(user_ids))
        for table, column in (
            ("users_userprofile", "user_id"),
            ("authtoken_token", "user_id"),
            ("auth_user_groups", "user_id"),
            ("auth_user_user_permissions", "user_id"),
            ("django_admin_log", "user_id"),
        ):
            self.db.execute(
                f"DELETE FROM {table} WHERE {column} IN ({placeholders})",
                user_ids,
            )
        return self.db.execute(
            f"DELETE FROM auth_user WHERE id IN ({placeholders})",
            user_ids,
        )
