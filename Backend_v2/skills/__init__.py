"""
@Description: Skill 注册中心，管理所有功能包的注册
"""

from skills.base import BaseSkill


class SkillRegistry:
    """Skill 注册中心（单例）"""

    _instance = None
    _skills: dict = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._skills = {}
        return cls._instance

    def register(self, skill: BaseSkill) -> None:
        self._skills[skill.name] = skill

    def get(self, name: str) -> BaseSkill:
        return self._skills.get(name)

    def list_skills(self) -> list:
        return list(self._skills.keys())

    def get_all_tools(self) -> list:
        """获取所有 Skill 的工具定义（用于 LangChain Agent）"""
        tools = []
        for skill in self._skills.values():
            tools.extend(skill.get_tools())
        return tools
