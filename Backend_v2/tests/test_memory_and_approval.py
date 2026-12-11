import unittest
from unittest.mock import AsyncMock, patch

from services.approval_service import DatabaseApprovalMiddleware
from services.memory_service import ConversationMemoryService


class _Vectors:
    def tolist(self):
        return [[0.1, 0.2]]


class _EmbeddingModel:
    def encode(self, texts, normalize_embeddings=True):
        return _Vectors()


class _Collection:
    def query(self, **kwargs):
        return {
            "documents": [["高相关记忆", "低相关记忆"]],
            "metadatas": [[{"conversation_id": 1}, {"conversation_id": 2}]],
            "distances": [[0.1, 0.9]],
        }


class ApprovalLogicTests(unittest.TestCase):
    def test_configured_tool_requires_approval(self):
        self.assertTrue(DatabaseApprovalMiddleware.requires_approval("search_news"))
        self.assertFalse(DatabaseApprovalMiddleware.requires_approval("google_search"))

    def test_fingerprint_is_stable_for_argument_order(self):
        first = DatabaseApprovalMiddleware.fingerprint("tool", {"b": 2, "a": 1})
        second = DatabaseApprovalMiddleware.fingerprint("tool", {"a": 1, "b": 2})
        self.assertEqual(first, second)

    def test_write_operation_is_described_as_write(self):
        operation_type, description = DatabaseApprovalMiddleware.describe(
            "delete_record", {"id": 1}
        )
        self.assertEqual(operation_type, "write")
        self.assertIn("修改数据库", description)


class MemorySearchTests(unittest.IsolatedAsyncioTestCase):
    async def test_search_filters_by_similarity(self):
        old_collection = ConversationMemoryService._collection
        old_model = ConversationMemoryService._embedding_model
        ConversationMemoryService._collection = _Collection()
        ConversationMemoryService._embedding_model = _EmbeddingModel()
        try:
            with patch.object(
                ConversationMemoryService, "_ensure_ready", new=AsyncMock(return_value=True)
            ):
                results = await ConversationMemoryService.search(1, "查询", 1)
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0]["content"], "高相关记忆")
            self.assertTrue(results[0]["is_current_conversation"])
        finally:
            ConversationMemoryService._collection = old_collection
            ConversationMemoryService._embedding_model = old_model


if __name__ == "__main__":
    unittest.main()
