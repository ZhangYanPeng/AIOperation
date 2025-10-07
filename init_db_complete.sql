-- 数据库初始化脚本
-- 创建表结构和默认用户

-- 创建用户表
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    role VARCHAR(20) NOT NULL DEFAULT 'user',
    is_active BOOLEAN NOT NULL DEFAULT true,
    permissions JSON,
    last_login_at TIMESTAMP,
    login_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE,
    is_deleted BOOLEAN DEFAULT false
);

-- 创建诊断会话表
CREATE TABLE IF NOT EXISTS diagnosissession (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    problem_description TEXT NOT NULL,
    initial_context JSON,
    session_config JSON,
    status VARCHAR(20) DEFAULT 'active',
    result_summary TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE,
    is_deleted BOOLEAN DEFAULT false
);

-- 创建会话消息表
CREATE TABLE IF NOT EXISTS sessionmessage (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES diagnosissession(id),
    message_type VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    metadata JSON,
    model_name VARCHAR(100),
    token_count INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE,
    is_deleted BOOLEAN DEFAULT false
);

-- 创建执行步骤表
CREATE TABLE IF NOT EXISTS executionstep (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES diagnosissession(id),
    step_sequence INTEGER NOT NULL,
    description TEXT NOT NULL,
    action_type VARCHAR(50) NOT NULL,
    action_config JSON,
    execution_result JSON,
    status VARCHAR(20) DEFAULT 'pending',
    error_message TEXT,
    duration_ms INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE,
    is_deleted BOOLEAN DEFAULT false
);

-- 创建执行任务表
CREATE TABLE IF NOT EXISTS executiontask (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    step_id UUID NOT NULL REFERENCES executionstep(id),
    task_type VARCHAR(50) NOT NULL,
    command TEXT,
    environment JSON,
    timeout_seconds INTEGER DEFAULT 300,
    status VARCHAR(20) DEFAULT 'pending',
    output TEXT,
    error_output TEXT,
    exit_code INTEGER,
    pid INTEGER,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE,
    is_deleted BOOLEAN DEFAULT false
);

-- 创建知识文档表
CREATE TABLE IF NOT EXISTS knowledgedocument (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(200) NOT NULL,
    content TEXT NOT NULL,
    document_type VARCHAR(50),
    source VARCHAR(200),
    metadata JSON,
    tags TEXT[],
    version INTEGER DEFAULT 1,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE,
    is_deleted BOOLEAN DEFAULT false
);

-- 创建知识块表
CREATE TABLE IF NOT EXISTS knowledgechunk (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES knowledgedocument(id),
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding_vector FLOAT[],
    chunk_metadata JSON,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE,
    is_deleted BOOLEAN DEFAULT false
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_users_username_active ON users(username, is_active);
CREATE INDEX IF NOT EXISTS idx_users_role_active ON users(role, is_active);
CREATE INDEX IF NOT EXISTS idx_diagnosissession_user_id ON diagnosissession(user_id);
CREATE INDEX IF NOT EXISTS idx_sessionmessage_session_id ON sessionmessage(session_id);
CREATE INDEX IF NOT EXISTS idx_executionstep_session_id ON executionstep(session_id);
CREATE INDEX IF NOT EXISTS idx_executiontask_step_id ON executiontask(step_id);

-- 插入默认用户（使用bcrypt加密的密码）
-- admin123 的 bcrypt hash
INSERT INTO users (id, username, email, password_hash, full_name, role, is_active, created_at, updated_at) 
VALUES (
    '00000000-0000-0000-0000-000000000001'::uuid,
    'admin',
    'admin@aioperation.com',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/UOdP.V1qV8Bf0iRzG',
    'System Administrator',
    'admin',
    true,
    NOW(),
    NOW()
) ON CONFLICT (username) DO NOTHING;

-- user123 的 bcrypt hash  
INSERT INTO users (id, username, email, password_hash, full_name, role, is_active, created_at, updated_at)
VALUES (
    '00000000-0000-0000-0000-000000000002'::uuid,
    'user',
    'user@aioperation.com', 
    '$2b$12$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi',
    'Test User',
    'user',
    true,
    NOW(),
    NOW()
) ON CONFLICT (username) DO NOTHING;