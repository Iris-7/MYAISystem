"""
@Description: Skill 注册中心，管理所有功能包的注册
"""

from skills.base import BaseSkill


class SkillRegistry:
    """Skill 注册中心（单例模式），统一管理所有技能包的注册与检索。"""

    _instance = None
    _skills: dict = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._skills = {}
        return cls._instance

    def register(self, skill: BaseSkill) -> None:
        """
        注册一个技能包。

        Args:
            skill: 继承自 BaseSkill 的技能实例，以其 name 属性作为注册键
        """
        self._skills[skill.name] = skill

    def get(self, name: str) -> BaseSkill:
        """按名称获取已注册的技能包，未找到时返回 None。"""
        return self._skills.get(name)

    def list_skills(self) -> list:
        """返回所有已注册技能的名称列表。"""
        return list(self._skills.keys())

    def get_all_tools(self) -> list:
        """
        聚合所有技能包的工具定义，供 LangChain Agent 统一调度。

        Returns:
            所有 Skill 的 Tool 对象列表
        """
        tools = []
        for skill in self._skills.values():
            tools.extend(skill.get_tools())
        return tools
