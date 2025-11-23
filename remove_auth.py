#!/usr/bin/env python3
"""
批量移除认证依赖的脚本
"""
import os
import re
from pathlib import Path

# 需要处理的文件列表
files_to_process = [
    "backend/app/api/v1/diagnosis.py",
    "backend/app/api/v1/diagnosis_stream.py",
    "backend/app/api/v1/execution.py",
    "backend/app/api/v1/knowledge.py",
    "backend/app/api/v1/queue.py",
]

def remove_auth_from_file(file_path: str):
    """移除文件中的认证依赖"""
    print(f"处理文件: {file_path}")
    
    if not os.path.exists(file_path):
        print(f"  ⚠️ 文件不存在: {file_path}")
        return
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original_content = content
    changes = 0
    
    # 1. 注释掉 from app.api.v1.auth import get_current_user
    if 'from app.api.v1.auth import get_current_user' in content:
        content = content.replace(
            'from app.api.v1.auth import get_current_user',
            '# from app.api.v1.auth import get_current_user  # 已移除认证'
        )
        changes += 1
        print(f"  ✓ 注释掉 import get_current_user")
    
    # 2. 注释掉函数参数中的 current_user: User = Depends(get_current_user)
    # 保留逗号和换行，但注释掉整行
    pattern1 = r'(\s+)(current_user: User = Depends\(get_current_user\),?\s*\n)'
    matches = re.findall(pattern1, content)
    if matches:
        content = re.sub(
            pattern1,
            r'\1# current_user: User = Depends(get_current_user),  # 已移除认证\n',
            content
        )
        changes += len(matches)
        print(f"  ✓ 注释掉 {len(matches)} 个 current_user 参数")
    
    # 3. 替换使用 current_user.id 的地方为 "anonymous"
    patterns_to_replace = [
        (r'user_id=str\(current_user\.id\)', 'user_id="anonymous"'),
        (r'user_id=current_user\.id', 'user_id="anonymous"'),
        (r'str\(current_user\.id\)', '"anonymous"'),
    ]
    
    for pattern, replacement in patterns_to_replace:
        matches = re.findall(pattern, content)
        if matches:
            content = re.sub(pattern, replacement, content)
            changes += len(matches)
            print(f"  ✓ 替换 {len(matches)} 个 user_id 为 anonymous")
    
    # 4. 移除对 current_user 的其他引用（检查但不自动修改）
    remaining_refs = re.findall(r'\bcurrent_user\b(?!.*#.*已移除认证)', content)
    if remaining_refs:
        print(f"  ⚠️ 仍有 {len(remaining_refs)} 处对 current_user 的引用需要手动检查")
    
    # 保存修改
    if content != original_content:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  ✅ 已保存 {changes} 处修改")
    else:
        print(f"  ℹ️ 无需修改")
    
    print()

def main():
    """主函数"""
    print("="*60)
    print("批量移除认证依赖")
    print("="*60)
    print()
    
    for file_path in files_to_process:
        remove_auth_from_file(file_path)
    
    print("="*60)
    print("处理完成！")
    print("="*60)

if __name__ == "__main__":
    main()
