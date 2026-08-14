#!/usr/bin/env python3
"""
Redis 缓存查看工具
用于查看 Redis 中存储的所有语义缓存内容（向量、响应、元数据）
"""

import redis
import json
import sys


def connect_redis(redis_url: str = 'redis://localhost:6379/0') -> redis.Redis:
    """连接 Redis 服务器"""
    try:
        r = redis.from_url(redis_url)
        r.ping()
        print(f"✓ 成功连接到 Redis 服务器: {redis_url}")
        return r
    except redis.ConnectionError as e:
        print(f"✗ Redis 连接失败: {str(e)}")
        print("请确保 Redis 服务器正在运行")
        sys.exit(1)


def get_all_cache_keys(r: redis.Redis) -> dict:
    """获取所有缓存键，按类型分组"""
    try:
        # 获取所有 cache 前缀的键
        all_keys = r.keys("*")
        
        if not all_keys:
            print("提示: 未找到任何缓存键")
            return {}
        
        # 按类型分组
        cache_groups = {
            'vectors': [],   # cache:*:vec:*
            'responses': [], # cache:*:resp:*
            'metadata': []   # cache:*:meta:*
        }
        
        for key in all_keys:
            key_str = key.decode('utf-8')
            if ':vec:' in key_str:
                cache_groups['vectors'].append(key)
            elif ':resp:' in key_str:
                cache_groups['responses'].append(key)
            elif ':meta:' in key_str:
                cache_groups['metadata'].append(key)
        
        print(f"\n缓存统计:")
        print(f"  - 向量数量: {len(cache_groups['vectors'])}")
        print(f"  - 响应数量: {len(cache_groups['responses'])}")
        print(f"  - 元数据数量: {len(cache_groups['metadata'])}")
        print(f"  - 总计: {len(all_keys)}")
        
        return cache_groups
    except Exception as e:
        print(f"获取键列表失败: {str(e)}")
        return {}


def display_vector_content(r: redis.Redis, keys: list):
    """显示向量内容"""
    if not keys:
        return
    
    print("\n" + "="*70)
    print("【向量数据】")
    print("="*70)
    
    for i, key in enumerate(keys, 1):
        try:
            vec_data = r.get(key)
            if vec_data:
                vec = json.loads(vec_data.decode('utf-8'))
                vec_len = len(vec)
                sample = vec[:5]  # 只显示前5个元素
                print(f"\n向量 {i}/{len(keys)}:")
                print(f"键名: {key.decode('utf-8')}")
                print(f"维度: {vec_len}")
                print(f"前5个值: {sample}...")
        except Exception as e:
            print(f"读取向量失败 {key}: {str(e)}")


def display_response_content(r: redis.Redis, keys: list):
    """显示响应内容"""
    if not keys:
        return
    
    print("\n" + "="*70)
    print("【响应数据】")
    print("="*70)
    
    for i, key in enumerate(keys, 1):
        try:
            resp = r.get(key)
            if resp:
                resp_str = resp.decode('utf-8')
                print(f"\n响应 {i}/{len(keys)}:")
                print(f"键名: {key.decode('utf-8')}")
                print(f"长度: {len(resp_str)} 字符")
                print(f"内容:\n{resp_str}")
        except Exception as e:
            print(f"读取响应失败 {key}: {str(e)}")


def display_metadata_content(r: redis.Redis, keys: list):
    """显示元数据内容"""
    if not keys:
        return
    
    print("\n" + "="*70)
    print("【元数据】")
    print("="*70)
    
    for i, key in enumerate(keys, 1):
        try:
            meta = r.get(key)
            if meta:
                meta_data = json.loads(meta.decode('utf-8'))
                print(f"\n元数据 {i}/{len(keys)}:")
                print(f"键名: {key.decode('utf-8')}")
                print(f"创建时间: {meta_data.get('created_at', '未知')}")
                print(f"最后访问: {meta_data.get('last_access', '未知')}")
                print(f"访问次数: {meta_data.get('access_count', 0)}")
        except Exception as e:
            print(f"读取元数据失败 {key}: {str(e)}")


def show_cache_summary(r: redis.Redis):
    """显示缓存汇总信息"""
    print("\n" + "="*70)
    print("【缓存汇总】")
    print("="*70)
    
    # 获取所有响应键
    resp_keys = r.keys("cache:*:resp:*")
    
    # 计算总字符数
    total_chars = 0
    for key in resp_keys:
        resp = r.get(key)
        if resp:
            total_chars += len(resp)
    
    print(f"总缓存条目: {len(resp_keys)}")
    print(f"总字符数: {total_chars:,}")
    
    # 检查是否有即将过期的缓存
    print("\n提示: 使用 Redis CLI 命令可以查看过期时间:")
    print("  redis-cli TTL cache:xxx:resp:xxx")


def main():
    """主函数"""
    print("="*70)
    print("Redis 语义缓存查看工具 - 完整版")
    print("="*70)
    
    # 连接 Redis
    r = connect_redis()
    
    # 获取所有缓存键
    cache_groups = get_all_cache_keys(r)
    
    if not cache_groups:
        print("\n没有找到缓存数据")
        return
    
    # 显示各类数据
    display_vector_content(r, cache_groups['vectors'])
    display_response_content(r, cache_groups['responses'])
    display_metadata_content(r, cache_groups['metadata'])
    
    # 显示汇总
    show_cache_summary(r)
    
    print("\n" + "="*70)
    print("查看完成")


if __name__ == "__main__":
    main()