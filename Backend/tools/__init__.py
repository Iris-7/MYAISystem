"""
@Description: 工具注册中心
管理所有可用工具的注册、查询和执行。
提供 get_tool_definitions() 获取 OpenAI function calling 格式的工具列表，
供 LLM 在对话中决定何时调用哪个工具。
"""

from typing import Dict, List, Optional, Any
from tools.base import BaseTool
from core.logger import get_logger

logger = get_logger(service="tool_registry")


class ToolRegistry:
    """
    工具注册中心（单例模式）。
    负责：
    1. 注册和管理所有工具实例
    2. 根据名称查找工具
    3. 生成 OpenAI function calling 格式的工具定义列表
    4. 根据 LLM 的工具调用指令执行对应工具
    """

    _instance: Optional["ToolRegistry"] = None
    _tools: Dict[str, BaseTool] = {}

    def __new__(cls):
        """单例模式，确保全局只有一个注册中心实例"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._tools = {}
        return cls._instance

    def register(self, tool: BaseTool) -> None:
        """
        注册一个工具到注册中心。
        Args:
            tool: BaseTool 的子类实例
        """
        self._tools[tool.name] = tool
        logger.info(f"Tool registered: {tool.name}")

    def get_tool(self, name: str) -> Optional[BaseTool]:
        """
        根据名称获取工具实例。
        Args:
            name: 工具名称
        Returns:
            工具实例，未找到则返回 None
        """
        return self._tools.get(name)

    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """
        获取所有已注册工具的 OpenAI function calling 格式定义。
        此列表会传递给 LLM API 的 tools 参数。
        Returns:
            工具定义字典的列表
        """
        return [tool.get_tool_definition() for tool in self._tools.values()]

    async def execute_tool(self, name: str, arguments: Dict[str, Any]) -> str:
        """
        根据工具名称和参数执行工具。
        Args:
            name: 工具名称
            arguments: LLM 传入的参数字典
        Returns:
            工具执行结果的字符串
        Raises:
            ValueError: 工具未注册时抛出
        """
        tool = self.get_tool(name)
        if not tool:
            raise ValueError(f"Tool not found: {name}")
        logger.info(f"Executing tool: {name}, arguments: {arguments}")
        result = await tool.execute(**arguments)
        logger.info(f"Tool {name} executed, result length: {len(result)}")
        return result


# 全局注册中心实例
registry = ToolRegistry()


def register_all_tools() -> None:
    """
    注册所有内置工具。
    在应用启动时调用，将各工具实例注册到全局注册中心。
    新增工具时，只需在此函数中添加注册逻辑即可。
    """
    from tools.web_search.tool import WebSearchTool

    registry.register(WebSearchTool())
    logger.info(f"All tools registered. Total: {len(registry.get_tool_definitions())}")
