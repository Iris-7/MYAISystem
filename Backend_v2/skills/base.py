"""
@Description: Skill 基类，定义功能包的标准接口
每个 Skill = Tool + Prompt + 业务逻辑
"""

from abc import ABC, abstractmethod
from typing import List


class BaseSkill(ABC):
    """
    技能包抽象基类。
    每个 Skill 由 Tool（工具）、Prompt（提示词）和业务逻辑组成，
    所有具体技能包必须实现此接口。
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """技能包的唯一标识名称。"""
        pass

    @abstractmethod
    def get_tools(self) -> List:
        """返回该 Skill 包含的工具列表，供 Agent 调用。"""
        pass

    @abstractmethod
    def get_system_prompt(self) -> str:
        """返回该 Skill 对应的系统提示词模板。"""
        pass
