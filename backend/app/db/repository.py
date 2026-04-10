from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any


class JobRepository:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON;")
        return connection

    def init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                PRAGMA foreign_keys = ON;

                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    cancel_requested INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    started_at TEXT,
                    finished_at TEXT,
                    settings_json TEXT NOT NULL,
                    output_dir TEXT NOT NULL,
                    download_ready INTEGER NOT NULL DEFAULT 0,
                    error_message TEXT
                );

                CREATE TABLE IF NOT EXISTS items (
                    item_id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL,
                    item_index INTEGER NOT NULL,
                    filename TEXT NOT NULL,
                    subject_prompt TEXT NOT NULL,
                    assembled_prompt TEXT NOT NULL,
                    applied_constraints_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT,
                    finished_at TEXT,
                    error_message TEXT,
                    FOREIGN KEY(job_id) REFERENCES jobs(job_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS images (
                    image_id TEXT PRIMARY KEY,
                    item_id TEXT NOT NULL,
                    image_index INTEGER NOT NULL,
                    filename TEXT NOT NULL,
                    status TEXT NOT NULL,
                    seed INTEGER,
                    width INTEGER,
                    height INTEGER,
                    format TEXT,
                    path TEXT,
                    comfy_prompt_id TEXT,
                    created_at TEXT NOT NULL,
                    finished_at TEXT,
                    error_message TEXT,
                    FOREIGN KEY(item_id) REFERENCES items(item_id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_items_job_id ON items(job_id);
                CREATE INDEX IF NOT EXISTS idx_images_item_id ON images(item_id);
                CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
                """
            )

    def _execute(self, query: str, params: tuple[Any, ...] = ()) -> None:
        with self._connect() as conn:
            conn.execute(query, params)

    def _execute_many(self, query: str, params: list[tuple[Any, ...]]) -> None:
        with self._connect() as conn:
            conn.executemany(query, params)

    def _fetchone(self, query: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(query, params).fetchone()
        return dict(row) if row else None

    def _fetchall(self, query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def create_job(self, job_id: str, status: str, created_at: str, settings_json: str, output_dir: str) -> None:
        self._execute(
            """
            INSERT INTO jobs(job_id, status, cancel_requested, created_at, settings_json, output_dir, download_ready)
            VALUES (?, ?, 0, ?, ?, ?, 0)
            """,
            (job_id, status, created_at, settings_json, output_dir),
        )

    def create_items(self, item_rows: list[tuple[Any, ...]]) -> None:
        self._execute_many(
            """
            INSERT INTO items(
                item_id, job_id, item_index, filename, subject_prompt, assembled_prompt,
                applied_constraints_json, status, started_at, finished_at, error_message
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            item_rows,
        )

    def create_images(self, image_rows: list[tuple[Any, ...]]) -> None:
        self._execute_many(
            """
            INSERT INTO images(
                image_id, item_id, image_index, filename, status, seed, width, height,
                format, path, comfy_prompt_id, created_at, finished_at, error_message
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            image_rows,
        )

    def update_job(self, job_id: str, **fields: Any) -> None:
        if not fields:
            return
        clause = ", ".join(f"{key}=?" for key in fields.keys())
        values = list(fields.values()) + [job_id]
        self._execute(f"UPDATE jobs SET {clause} WHERE job_id=?", tuple(values))

    def update_item(self, item_id: str, **fields: Any) -> None:
        if not fields:
            return
        clause = ", ".join(f"{key}=?" for key in fields.keys())
        values = list(fields.values()) + [item_id]
        self._execute(f"UPDATE items SET {clause} WHERE item_id=?", tuple(values))

    def update_image(self, image_id: str, **fields: Any) -> None:
        if not fields:
            return
        clause = ", ".join(f"{key}=?" for key in fields.keys())
        values = list(fields.values()) + [image_id]
        self._execute(f"UPDATE images SET {clause} WHERE image_id=?", tuple(values))

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        return self._fetchone("SELECT * FROM jobs WHERE job_id=?", (job_id,))

    def get_image(self, image_id: str) -> dict[str, Any] | None:
        return self._fetchone("SELECT * FROM images WHERE image_id=?", (image_id,))

    def get_items_for_job(self, job_id: str) -> list[dict[str, Any]]:
        return self._fetchall("SELECT * FROM items WHERE job_id=? ORDER BY item_index ASC", (job_id,))

    def get_images_for_item(self, item_id: str) -> list[dict[str, Any]]:
        return self._fetchall("SELECT * FROM images WHERE item_id=? ORDER BY image_index ASC", (item_id,))

    def get_successful_images_for_job(self, job_id: str) -> list[dict[str, Any]]:
        return self._fetchall(
            """
            SELECT images.*
            FROM images
            JOIN items ON items.item_id = images.item_id
            WHERE items.job_id=? AND images.status='completed' AND images.path IS NOT NULL
            ORDER BY items.item_index ASC, images.image_index ASC
            """,
            (job_id,),
        )

    def list_jobs(self, page: int, page_size: int, status: str | None = None) -> tuple[list[dict[str, Any]], int]:
        offset = (page - 1) * page_size
        params: list[Any] = []
        where_clause = ""
        if status:
            where_clause = "WHERE j.status=?"
            params.append(status)

        rows = self._fetchall(
            f"""
            SELECT
                j.*,
                (SELECT COUNT(*) FROM items WHERE job_id=j.job_id) AS total_items,
                (SELECT COUNT(*) FROM items WHERE job_id=j.job_id AND status='completed') AS completed_items,
                (SELECT COUNT(*) FROM items WHERE job_id=j.job_id AND status='failed') AS failed_items,
                (
                    SELECT COUNT(*)
                    FROM images
                    JOIN items ON items.item_id = images.item_id
                    WHERE items.job_id=j.job_id AND images.status='completed'
                ) AS completed_images
            FROM jobs j
            {where_clause}
            ORDER BY j.created_at DESC
            LIMIT ? OFFSET ?
            """,
            tuple(params + [page_size, offset]),
        )
        total_row = self._fetchone(f"SELECT COUNT(*) AS total FROM jobs j {where_clause}", tuple(params))
        total = int(total_row["total"]) if total_row else 0
        return rows, total

    def set_cancel_requested(self, job_id: str) -> None:
        self._execute("UPDATE jobs SET cancel_requested=1 WHERE job_id=?", (job_id,))

    def cancel_pending_after_item(self, job_id: str, current_item_index: int) -> None:
        item_ids = self._fetchall(
            "SELECT item_id FROM items WHERE job_id=? AND item_index>? AND status='queued'",
            (job_id, current_item_index),
        )
        for row in item_ids:
            item_id = row["item_id"]
            self.update_item(item_id, status="cancelled")
            self._execute("UPDATE images SET status='cancelled' WHERE item_id=? AND status='queued'", (item_id,))

    def cancel_pending_images_for_item(self, item_id: str) -> None:
        self._execute("UPDATE images SET status='cancelled' WHERE item_id=? AND status='queued'", (item_id,))

    def recover_interrupted_jobs(self, message: str, finished_at: str) -> None:
        interrupted = self._fetchall("SELECT job_id FROM jobs WHERE status IN ('queued', 'running')")
        for row in interrupted:
            job_id = row["job_id"]
            self.update_job(job_id, status="failed", finished_at=finished_at, error_message=message)
            self._execute(
                """
                UPDATE items
                SET status='failed', finished_at=?, error_message=?
                WHERE job_id=? AND status IN ('queued', 'running')
                """,
                (finished_at, message, job_id),
            )
            self._execute(
                """
                UPDATE images
                SET status='failed', finished_at=?, error_message=?
                WHERE item_id IN (SELECT item_id FROM items WHERE job_id=?) AND status IN ('queued', 'running')
                """,
                (finished_at, message, job_id),
            )

    def delete_job(self, job_id: str) -> None:
        self._execute("DELETE FROM jobs WHERE job_id=?", (job_id,))
