"""
@Description: Skill 基类，定义功能包的标准接口
每个 Skill = Tool + Prompt + 业务逻辑
"""

from abc import ABC, abstractmethod
from typing import List


class BaseSkill(ABC):

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def get_tools(self) -> List:
        """返回该 Skill 包含的工具列表"""
        pass

    @abstractmethod
    def get_system_prompt(self) -> str:
        """返回该 Skill 的系统提示词"""
        pass
