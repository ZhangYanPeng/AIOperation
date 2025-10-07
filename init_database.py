#!/usr/bin/env python3
"""
数据库初始化脚本
创建表结构并插入默认用户
"""

import asyncio
import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
backend_path = project_root / "backend"
sys.path.insert(0, str(backend_path))

async def main():
    """主函数"""
    try:
        # 导入必要的模块
        from app.models.database.connection import init_db, get_session, engine
        from app.models.database.user import User
        from app.core.security import get_password_hash
        import uuid
        from sqlalchemy import text
        
        print("🔧 开始初始化数据库...")
        
        # 初始化数据库表结构
        await init_db()
        print("✅ 数据库表创建完成")
        
        # 创建默认用户
        async with engine.begin() as conn:
            # 检查是否已存在admin用户
            result = await conn.execute(text("SELECT COUNT(*) FROM users WHERE username = 'admin'"))
            admin_exists = result.scalar()
            
            if admin_exists == 0:
                # 创建admin用户
                admin_id = "00000000-0000-0000-0000-000000000001"
                admin_password_hash = get_password_hash("admin123")
                
                await conn.execute(text("""
                    INSERT INTO users (id, username, email, password_hash, full_name, role, is_active, created_at, updated_at)
                    VALUES (:id, :username, :email, :password_hash, :full_name, :role, :is_active, NOW(), NOW())
                """), {
                    "id": admin_id,
                    "username": "admin",
                    "email": "admin@aioperation.com",
                    "password_hash": admin_password_hash,
                    "full_name": "System Administrator",
                    "role": "admin",
                    "is_active": True
                })
                print("✅ 创建默认admin用户: admin / admin123")
            else:
                print("ℹ️  admin用户已存在")
            
            # 检查是否已存在test用户
            result = await conn.execute(text("SELECT COUNT(*) FROM users WHERE username = 'user'"))
            user_exists = result.scalar()
            
            if user_exists == 0:
                # 创建test用户
                user_id = "00000000-0000-0000-0000-000000000002"
                user_password_hash = get_password_hash("user123")
                
                await conn.execute(text("""
                    INSERT INTO users (id, username, email, password_hash, full_name, role, is_active, created_at, updated_at)
                    VALUES (:id, :username, :email, :password_hash, :full_name, :role, :is_active, NOW(), NOW())
                """), {
                    "id": user_id,
                    "username": "user",
                    "email": "user@aioperation.com", 
                    "password_hash": user_password_hash,
                    "full_name": "Test User",
                    "role": "user",
                    "is_active": True
                })
                print("✅ 创建默认test用户: user / user123")
            else:
                print("ℹ️  test用户已存在")
        
        # 验证用户创建
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT username, email, role, is_active FROM users ORDER BY username"))
            users = result.fetchall()
            
            print("\n📋 当前用户列表:")
            for user in users:
                print(f"  - {user.username} ({user.email}) - {user.role} - {'激活' if user.is_active else '未激活'}")
        
        print("\n🎉 数据库初始化完成！")
        print("📍 可以使用以下账号登录:")
        print("   管理员: admin / admin123")
        print("   普通用户: user / user123")
        
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        # 关闭数据库连接
        try:
            await engine.dispose()
        except:
            pass

if __name__ == "__main__":
    asyncio.run(main())