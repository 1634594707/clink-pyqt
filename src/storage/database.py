from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator, Optional

from src.storage.models import ClipboardEntry, ContentType


class Database:
    def __init__(self, db_path: str) -> None:
        self.db_path = str(Path(db_path))
        self._init_db()

    @contextmanager
    def get_connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self.get_connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS clipboard_history (
                    id TEXT PRIMARY KEY,
                    content_type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    preview TEXT,
                    timestamp TEXT NOT NULL,
                    size INTEGER DEFAULT 0,
                    favorite INTEGER DEFAULT 0,
                    source_device TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_clipboard_timestamp
                ON clipboard_history(timestamp DESC);

                CREATE INDEX IF NOT EXISTS idx_clipboard_favorite
                ON clipboard_history(favorite);
                """
            )

    def add_entry(self, entry: ClipboardEntry) -> bool:
        with self.get_connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO clipboard_history
                (id, content_type, content, preview, timestamp, size, favorite, source_device)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.id,
                    entry.content_type.value,
                    entry.content,
                    entry.preview,
                    entry.timestamp.isoformat(),
                    entry.size,
                    1 if entry.favorite else 0,
                    entry.source_device,
                ),
            )
        return True

    def get_history(self, limit: int = 100) -> list[ClipboardEntry]:
        with self.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, content_type, content, preview, timestamp, size, favorite, source_device
                FROM clipboard_history
                ORDER BY favorite DESC, timestamp DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [self._row_to_entry(row) for row in rows]

    def delete_entry(self, entry_id: str) -> None:
        with self.get_connection() as conn:
            conn.execute("DELETE FROM clipboard_history WHERE id = ?", (entry_id,))

    def set_favorite(self, entry_id: str, favorite: bool) -> None:
        with self.get_connection() as conn:
            conn.execute(
                "UPDATE clipboard_history SET favorite = ? WHERE id = ?",
                (1 if favorite else 0, entry_id),
            )

    def clear_history(self) -> None:
        with self.get_connection() as conn:
            conn.execute("DELETE FROM clipboard_history")

    def _row_to_entry(self, row: sqlite3.Row) -> ClipboardEntry:
        ts_raw: Optional[str] = row["timestamp"]
        ts = datetime.fromisoformat(ts_raw) if ts_raw else datetime.now()

        return ClipboardEntry(
            id=str(row["id"]),
            content_type=ContentType(str(row["content_type"])),
            content=str(row["content"]),
            preview=str(row["preview"] or ""),
            timestamp=ts,
            size=int(row["size"] or 0),
            favorite=bool(row["favorite"] or 0),
            source_device=row["source_device"],
        )
