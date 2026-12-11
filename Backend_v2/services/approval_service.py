"""Agent 数据库工具调用的人机审批中间件。"""

import hashlib
import json
import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select

from core.config import settings
from core.database import AsyncSessionLocal
from models.db_operation_approval import DatabaseOperationApproval


class DatabaseApprovalMiddleware:
    """对配置为数据库操作的工具进行说明、暂停、授权和审计。"""

    @staticmethod
    def required_tools() -> set[str]:
        return {name.strip() for name in settings.DB_APPROVAL_REQUIRED_TOOLS.split(",") if name.strip()}

    @classmethod
    def requires_approval(cls, tool_name: str) -> bool:
        return tool_name in cls.required_tools()

    @staticmethod
    def fingerprint(tool_name: str, args: dict[str, Any], operation_type: str = "read") -> str:
        """
        生成审批指纹。
        - read 操作：只按 tool_name 生成指纹（批准一次即可，不同参数不再重复审批）
        - write 操作：按 tool_name + args 生成精确指纹（每次参数变化都需要单独审批）
        """
        if operation_type == "read":
            canonical = json.dumps({"tool": tool_name}, ensure_ascii=False, sort_keys=True)
        else:
            canonical = json.dumps(
                {"tool": tool_name, "args": args}, ensure_ascii=False, sort_keys=True, default=str
            )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @staticmethod
    def describe(tool_name: str, args: dict[str, Any]) -> tuple[str, str]:
        lowered = tool_name.lower()
        operation_type = "write" if any(
            token in lowered for token in ("insert", "create", "update", "delete", "drop", "write")
        ) else "read"
        labels = {
            "search_news": "查询资讯数据库",
            "search_knowledge_base": "查询向量知识库",
            "analyze_data": "读取业务数据并执行分析",
        }
        action = labels.get(tool_name, f"调用数据库工具 {tool_name}")
        if operation_type == "read":
            risk = "这是只读查询，不会修改数据。批准一次后，同一会话内该工具的后续调用无需重复审批。"
        else:
            risk = "这会修改数据库中的数据，需要每次操作单独审批。"
        safe_args = json.dumps(args, ensure_ascii=False, sort_keys=True, default=str)
        return operation_type, (
            f"将要{action}。操作参数：{safe_args}。{risk}"
        )

    @classmethod
    async def authorize_or_request(
        cls, user_id: int, conversation_id: int, tool_name: str, args: dict[str, Any]
    ) -> tuple[str, DatabaseOperationApproval]:
        # 先判断操作类型，再决定指纹粒度
        operation_type, description = cls.describe(tool_name, args)
        fingerprint = cls.fingerprint(tool_name, args, operation_type)
        now = datetime.utcnow()
        async with AsyncSessionLocal() as db:
            stmt = select(DatabaseOperationApproval).where(
                DatabaseOperationApproval.user_id == user_id,
                DatabaseOperationApproval.conversation_id == conversation_id,
                DatabaseOperationApproval.fingerprint == fingerprint,
                DatabaseOperationApproval.status.in_(["pending", "approved", "executed", "rejected"]),
            ).order_by(DatabaseOperationApproval.created_at.desc())
            record = (await db.execute(stmt)).scalars().first()

            if record and record.expires_at <= now and record.status in {"pending", "approved"}:
                record.status = "expired"
                await db.commit()
                record = None

            if record:
                return record.status, record

            normalized_args = json.loads(json.dumps(args, ensure_ascii=False, default=str))
            record = DatabaseOperationApproval(
                id=str(uuid.uuid4()),
                user_id=user_id,
                conversation_id=conversation_id,
                tool_name=tool_name,
                operation_type=operation_type,
                operation_args=normalized_args,
                fingerprint=fingerprint,
                description=description,
                status="pending",
                expires_at=now + timedelta(minutes=settings.DB_APPROVAL_EXPIRE_MINUTES),
            )
            db.add(record)
            await db.commit()
            await db.refresh(record)
            return "pending", record

    @staticmethod
    def serialize(record: DatabaseOperationApproval) -> dict[str, Any]:
        return {
            "approval_id": record.id,
            "user_id": record.user_id,
            "conversation_id": record.conversation_id,
            "tool_name": record.tool_name,
            "operation_type": record.operation_type,
            "operation_args": record.operation_args,
            "description": record.description,
            "status": record.status,
            "expires_at": record.expires_at.isoformat(),
        }

    @staticmethod
    async def decide(approval_id: str, user_id: int, approved: bool, note: str | None = None) -> dict:
        async with AsyncSessionLocal() as db:
            record = await db.get(DatabaseOperationApproval, approval_id)
            if not record or record.user_id != user_id:
                raise ValueError("审批记录不存在")
            if record.status not in {"pending", "rejected"}:
                raise ValueError(f"审批记录当前状态为 {record.status}，不能重复处理")
            if record.expires_at <= datetime.utcnow():
                record.status = "expired"
                await db.commit()
                raise ValueError("审批记录已过期")
            record.status = "approved" if approved else "rejected"
            record.decision_note = note
            record.decided_at = datetime.utcnow()
            await db.commit()
            await db.refresh(record)
            return DatabaseApprovalMiddleware.serialize(record)

    @staticmethod
    async def mark_executed(approval_id: str) -> None:
        async with AsyncSessionLocal() as db:
            record = await db.get(DatabaseOperationApproval, approval_id)
            if record and record.status == "approved":
                record.status = "executed"
                record.executed_at = datetime.utcnow()
                await db.commit()

    @staticmethod
    async def list_pending(user_id: int, conversation_id: int | None = None) -> list[dict]:
        async with AsyncSessionLocal() as db:
            stmt = select(DatabaseOperationApproval).where(
                DatabaseOperationApproval.user_id == user_id,
                DatabaseOperationApproval.status == "pending",
                DatabaseOperationApproval.expires_at > datetime.utcnow(),
            )
            if conversation_id is not None:
                stmt = stmt.where(DatabaseOperationApproval.conversation_id == conversation_id)
            records = (await db.execute(stmt.order_by(DatabaseOperationApproval.created_at.desc()))).scalars().all()
            return [DatabaseApprovalMiddleware.serialize(record) for record in records]
