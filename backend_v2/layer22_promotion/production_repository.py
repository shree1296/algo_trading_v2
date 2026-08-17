from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from threading import RLock
from typing import Any


class ProductionRepository:

    def __init__(self) -> None:
        self._lock = RLock()

        self._db_path = os.environ.get(
            "ROMALA_REPOSITORY_DB_PATH",
            os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                "storage",
                "predictions.db",
            ),
        )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._db_path)
        connection.row_factory = sqlite3.Row
        return connection

    @staticmethod
    def _serialize(
        payload: dict[str, Any],
    ) -> str:
        return json.dumps(
            payload,
            ensure_ascii=False,
            separators=(",", ":"),
            default=str,
        )

    @staticmethod
    def _deserialize(
        payload_json: str,
    ) -> dict[str, Any]:
        value = json.loads(payload_json)

        if not isinstance(value, dict):
            raise ValueError(
                "repository payload must deserialize to a dict"
            )

        return value

    @staticmethod
    def _metadata(
        payload: dict[str, Any],
    ):
        model_id = payload.get("model_id")
        version_id = payload.get("version_id")
        record_type = payload.get("record_type")

        if model_id is not None:
            model_id = str(model_id)

        if version_id is not None:
            version_id = str(version_id)

        if record_type is not None:
            record_type = str(record_type)

        return (
            model_id,
            version_id,
            record_type,
        )

    def save(
        self,
        namespace: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:

        with self._lock:
            connection = self._connect()

            try:
                connection.execute("BEGIN IMMEDIATE")

                row = connection.execute(
                    """
                    SELECT COALESCE(MAX(sequence_no), 0) + 1
                    FROM repository_records
                    WHERE namespace = ?
                    """,
                    (namespace,),
                ).fetchone()

                sequence_no = int(row[0])

                (
                    model_id,
                    version_id,
                    record_type,
                ) = self._metadata(payload)

                connection.execute(
                    """
                    INSERT INTO repository_records (
                        namespace,
                        sequence_no,
                        created_at,
                        model_id,
                        version_id,
                        record_type,
                        payload_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        namespace,
                        sequence_no,
                        datetime.now(
                            timezone.utc
                        ).isoformat(),
                        model_id,
                        version_id,
                        record_type,
                        self._serialize(payload),
                    ),
                )

                connection.commit()

                return payload

            except Exception:
                connection.rollback()
                raise

            finally:
                connection.close()

    def list(
        self,
        namespace: str,
    ) -> list[dict[str, Any]]:

        with self._lock:
            connection = self._connect()

            try:
                rows = connection.execute(
                    """
                    SELECT payload_json
                    FROM repository_records
                    WHERE namespace = ?
                    ORDER BY sequence_no ASC, id ASC
                    """,
                    (namespace,),
                ).fetchall()

                return [
                    self._deserialize(
                        row["payload_json"]
                    )
                    for row in rows
                ]

            finally:
                connection.close()

    def get_latest(
        self,
        namespace: str,
    ) -> dict[str, Any] | None:

        with self._lock:
            connection = self._connect()

            try:
                row = connection.execute(
                    """
                    SELECT payload_json
                    FROM repository_records
                    WHERE namespace = ?
                    ORDER BY sequence_no DESC, id DESC
                    LIMIT 1
                    """,
                    (namespace,),
                ).fetchone()

                if row is None:
                    return None

                return self._deserialize(
                    row["payload_json"]
                )

            finally:
                connection.close()

    def activate_model(
        self,
        model_id: str,
    ) -> dict[str, Any] | None:

        with self._lock:

            models = self.list(
                "PRODUCTION_MODELS"
            )

            latest = (
                models[-1]
                if models
                else None
            )

            if (
                not latest
                or latest.get("model_id") != model_id
            ):
                model = None

                for candidate in reversed(models):

                    if (
                        candidate.get("model_id")
                        == model_id
                    ):
                        model = candidate
                        break

                if model is None:
                    return None

            else:
                model = latest

            self.save(
                "ACTIVE_MODEL",
                model,
            )

            self.save(
                "MODEL_HISTORY",
                {
                    "action": "activate",
                    "model": model,
                },
            )

            return model

    def rollback(
        self,
        version_id: str,
    ) -> dict[str, Any] | None:

        with self._lock:

            history = self.list(
                "MODEL_HISTORY"
            )

            for entry in reversed(history):

                model = entry.get("model")

                if (
                    model
                    and model.get("version_id")
                    == version_id
                ):
                    self.save(
                        "ACTIVE_MODEL",
                        model,
                    )

                    self.save(
                        "ROLLBACK_HISTORY",
                        {
                            "action": "rollback",
                            "version": version_id,
                        },
                    )

                    return model

            return None
