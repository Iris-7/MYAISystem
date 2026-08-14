"""
@Description: 工具基类模块
定义所有工具的抽象基类 BaseTool，所有自定义工具都必须继承此类。
提供统一的接口规范：name（工具名称）、description（工具描述）、
parameters（参数JSON Schema）、execute（执行逻辑）。
"""

from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseTool(ABC):
    """
    工具抽象基类。
    所有工具必须继承此类并实现以下属性和方法：
    - name: 工具的唯一标识名称（英文，供 LLM function calling 使用）
    - description: 工具的功能描述（供 LLM 判断何时调用此工具）
    - parameters: 工具的参数 JSON Schema（OpenAI function calling 格式）
    - execute(): 工具的实际执行逻辑
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """工具名称，必须是英文标识符，供 LLM function calling 使用"""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """工具描述，帮助 LLM 理解何时应该调用此工具"""
        pass

    @property
    @abstractmethod
    def parameters(self) -> Dict[str, Any]:
        """
        工具参数的 JSON Schema，遵循 OpenAI function calling 规范。
        示例:
        {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"}
            },
            "required": ["query"]
        }
        """
        pass

    @abstractmethod
    async def execute(self, **kwargs) -> str:
        """
        执行工具逻辑。
        Args:
            **kwargs: 由 LLM 传入的参数，与 parameters 中定义的字段对应
        Returns:
            str: 工具执行结果，会被传回给 LLM 作为上下文
        """
        pass

    def get_tool_definition(self) -> Dict[str, Any]:
        """
        生成 OpenAI function calling 格式的工具定义。
        此方法不需要子类重写，直接调用即可得到标准的工具描述字典。
        """
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            }
        }
