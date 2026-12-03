# services/database.py
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime
from typing import Optional, List, Dict, Any
import logging

logger = logging.getLogger(__name__)


class MongoStore:
    def __init__(self, uri: str, db_name: str):
        self.client = AsyncIOMotorClient(uri, serverSelectionTimeoutMS=2500)
        self.db = self.client[db_name]

        self.uploads = self.db["uploads"]
        self.sessions = self.db["chat_sessions"]
        self.messages = self.db["chat_messages"]

        # In-memory degraded-mode fallback when MongoDB is offline
        self._mem_uploads: List[Dict[str, Any]] = []
        self._mem_sessions: Dict[str, Dict[str, Any]] = {}
        self._mem_messages: Dict[str, List[Dict[str, Any]]] = {}
        logger.info(f"[mongo] initialized client for {db_name}")

    async def ping(self) -> bool:
        try:
            await self.client.admin.command("ping")
            return True
        except Exception:
            return False

    async def ensure_indexes(self):
        """Create indexes for common queries."""
        await self.uploads.create_index("document_id", unique=True)
        await self.uploads.create_index("uploaded_at")
        await self.sessions.create_index("session_id", unique=True)
        await self.sessions.create_index("created_at")
        await self.messages.create_index("session_id")
        await self.messages.create_index("created_at")

    # -------- Uploads --------

    async def save_upload(
        self,
        document_id: str,
        filename: str,
        pages_processed: int,
        size_bytes: int,
    ) -> str:
        doc = {
            "document_id": document_id,
            "filename": filename,
            "pages_processed": pages_processed,
            "size_bytes": size_bytes,
            "uploaded_at": datetime.utcnow(),
        }
        try:
            await self.uploads.insert_one(doc)
        except Exception as e:
            logger.warning(f"[mongo] save_upload degraded to memory: {e}")
            self._mem_uploads.insert(0, {**doc, "_id": document_id})
        return document_id

    async def list_uploads(self) -> List[Dict[str, Any]]:
        try:
            cursor = self.uploads.find().sort("uploaded_at", -1)
            out = []
            async for doc in cursor:
                doc["_id"] = str(doc["_id"])
                out.append(doc)
            return out
        except Exception as e:
            logger.warning(f"[mongo] list_uploads degraded to memory: {e}")
            return list(self._mem_uploads)

    # -------- Chat sessions --------

    async def create_session(self, session_id: str) -> str:
        try:
            await self.sessions.update_one(
                {"session_id": session_id},
                {"$setOnInsert": {
                    "session_id": session_id,
                    "created_at": datetime.utcnow(),
                }},
                upsert=True,
            )
        except Exception as e:
            logger.warning(f"[mongo] create_session degraded to memory: {e}")
            self._mem_sessions.setdefault(
                session_id,
                {"_id": session_id, "session_id": session_id, "created_at": datetime.utcnow()},
            )
        return session_id

    async def list_sessions(self) -> List[Dict[str, Any]]:
        try:
            cursor = self.sessions.find().sort("created_at", -1)
            out = []
            async for doc in cursor:
                doc["_id"] = str(doc["_id"])
                out.append(doc)
            return out
        except Exception as e:
            logger.warning(f"[mongo] list_sessions degraded to memory: {e}")
            return sorted(self._mem_sessions.values(), key=lambda x: x["created_at"], reverse=True)

    async def delete_session(self, session_id: str):
        self._mem_sessions.pop(session_id, None)
        self._mem_messages.pop(session_id, None)
        try:
            await self.sessions.delete_one({"session_id": session_id})
            await self.messages.delete_many({"session_id": session_id})
        except Exception as e:
            logger.warning(f"[mongo] delete_session degraded: {e}")

    # -------- Messages --------

    async def save_message(
        self,
        session_id: str,
        role: str,  # "user" | "assistant"
        content: str,
        citations: Optional[List[int]] = None,
        sources: Optional[List[Dict[str, Any]]] = None,
    ):
        msg = {
            "session_id": session_id,
            "role": role,
            "content": content,
            "citations": citations or [],
            "sources": sources or [],
            "created_at": datetime.utcnow(),
        }
        try:
            await self.messages.insert_one(msg)
        except Exception as e:
            logger.warning(f"[mongo] save_message degraded to memory: {e}")
            self._mem_sessions.setdefault(
                session_id,
                {"_id": session_id, "session_id": session_id, "created_at": datetime.utcnow()},
            )
            self._mem_messages.setdefault(session_id, []).append({**msg, "_id": f"mem-{len(self._mem_messages.get(session_id, []))}"})

    async def get_history(
        self, session_id: str, limit: int = 100
    ) -> List[Dict[str, Any]]:
        try:
            cursor = (
                self.messages
                .find({"session_id": session_id})
                .sort("created_at", 1)
                .limit(limit)
            )
            out = []
            async for doc in cursor:
                doc["_id"] = str(doc["_id"])
                out.append(doc)
            return out
        except Exception as e:
            logger.warning(f"[mongo] get_history degraded to memory: {e}")
            return list(self._mem_messages.get(session_id, []))[-limit:]

    async def clear_history(self, session_id: str) -> int:
        result = await self.messages.delete_many({"session_id": session_id})
        return result.deleted_count