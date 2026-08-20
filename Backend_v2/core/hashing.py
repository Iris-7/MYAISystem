"""
@Description: bcrypt 密码哈希与验证
"""

import bcrypt


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    校验明文密码是否与存储的哈希值匹配。

    :param plain_password: 用户输入的明文密码
    :param hashed_password: 数据库中存储的 bcrypt 哈希串
    :return: 匹配返回 True，否则返回 False
    """
    return bcrypt.checkpw(
        plain_password.encode('utf-8'),
        hashed_password.encode('utf-8')
    )


def get_password_hash(password: str) -> str:
    """
    对明文密码进行 bcrypt 哈希处理。

    :param password: 明文密码
    :return: bcrypt 哈希后的字符串
    """
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
