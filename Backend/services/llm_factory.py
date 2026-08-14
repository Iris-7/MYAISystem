"""
@Description: LLM服务工厂类，用于创建不同的LLM服务实例
"""
from core.config import settings, ServiceType
from services.deepseek_service import DeepseekService
from services.ollama_service import OllamaService

class LLMFactory:
    @staticmethod # 静态方法，不需要实例化，通过类直接调用
    def create_chat_service():
        """创建聊天服务实例"""
        if settings.CHAT_SERVICE == ServiceType.DEEPSEEK:
            return DeepseekService()
        elif settings.CHAT_SERVICE == ServiceType.OLLAMA:
            return OllamaService()
        else:
            raise ValueError(f"Unsupported service type: {settings.CHAT_SERVICE}")
