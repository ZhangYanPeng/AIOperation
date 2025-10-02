-- 初始化数据库脚本
-- 创建用户表的初始数据

-- 创建默认管理员用户 (密码: admin123)
INSERT INTO users (id, username, email, password_hash, full_name, role, is_active, created_at, updated_at) 
VALUES (
    '00000000-0000-0000-0000-000000000001'::uuid,
    'admin',
    'admin@aioperation.com',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8.UOdP/V1qV8Bf0iRzG', -- admin123
    'System Administrator',
    'admin',
    true,
    NOW(),
    NOW()
) ON CONFLICT (username) DO NOTHING;

-- 创建默认普通用户 (密码: user123)
INSERT INTO users (id, username, email, password_hash, full_name, role, is_active, created_at, updated_at)
VALUES (
    '00000000-0000-0000-0000-000000000002'::uuid,
    'user',
    'user@aioperation.com', 
    '$2b$12$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', -- user123
    'Test User',
    'user',
    true,
    NOW(),
    NOW()
) ON CONFLICT (username) DO NOTHING;