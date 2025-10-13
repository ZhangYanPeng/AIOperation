# Prometheus 配置

<cite>
**本文档引用的文件**
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml)
- [alert_rules.yml](file://monitoring/prometheus/alert_rules.yml)
- [metrics.py](file://backend/app/middleware/metrics.py)
- [docker-compose.yml](file://docker-compose.yml)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构概述](#架构概述)
5. [详细组件分析](#详细组件分析)
6. [依赖分析](#依赖分析)
7. [性能考虑](#性能考虑)
8. [故障排除指南](#故障排除指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本文档详细说明了智能运维系统的Prometheus监控配置，涵盖`prometheus.yml`中的全局配置、抓取任务定义、服务发现机制、采集间隔与超时设置，以及`alert_rules.yml`中定义的告警规则。文档还提供了配置验证方法、热加载机制和常见配置错误的排查指南。

## 项目结构
本项目采用微服务架构，包含多个服务组件，如后端服务、数据库、缓存、向量数据库、监控系统等。Prometheus配置文件位于`monitoring/prometheus/`目录下，包括`prometheus.yml`和`alert_rules.yml`。

```mermaid
graph TD
A[Prometheus] --> B[prometheus.yml]
A --> C[alert_rules.yml]
B --> D[全局配置]
B --> E[抓取配置]
B --> F[告警管理器配置]
C --> G[系统资源告警]
C --> H[服务可用性告警]
C --> I[数据库监控告警]
C --> J[智能体性能告警]
C --> K[知识库性能告警]
C --> L[执行引擎告警]
C --> M[业务指标告警]
C --> N[Celery 任务队列告警]
```

**图表来源**
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml)
- [alert_rules.yml](file://monitoring/prometheus/alert_rules.yml)

**章节来源**
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml)
- [alert_rules.yml](file://monitoring/prometheus/alert_rules.yml)

## 核心组件
### 全局配置
`prometheus.yml`中的全局配置定义了默认的抓取间隔、规则评估间隔和外部标签：
```yaml
global:
  scrape_interval: 15s       # 默认抓取间隔
  evaluation_interval: 15s   # 规则评估间隔
  external_labels:
    monitor: 'ai-operation-monitor'
```

### 抓取配置
抓取配置定义了多个`job_name`，每个`job_name`对应一个服务或组件的监控任务。例如，`ai-operation-backend`监控后端服务，`postgres`监控PostgreSQL数据库，`redis`监控Redis缓存等。

### 告警规则
`alert_rules.yml`中定义了多个告警规则组，每个组包含多个具体的告警规则。例如，`system_alerts`组包含CPU使用率过高、内存使用率过高、磁盘空间不足等告警规则。

**章节来源**
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml#L1-L20)
- [alert_rules.yml](file://monitoring/prometheus/alert_rules.yml#L1-L35)

## 架构概述
Prometheus通过配置文件`prometheus.yml`定义了多个抓取任务，每个任务对应一个服务或组件。Prometheus定期从这些服务或组件的`/metrics`端点抓取指标数据，并存储在时间序列数据库中。告警规则定义在`alert_rules.yml`中，Prometheus根据这些规则评估指标数据，当满足条件时触发告警并发送到Alertmanager。

```mermaid
graph TD
A[Prometheus] --> B[抓取任务]
B --> C[ai-operation-backend]
B --> D[postgres]
B --> E[redis]
B --> F[qdrant]
B --> G[nginx]
B --> H[node-exporter]
B --> I[celery-exporter]
A --> J[告警规则]
J --> K[system_alerts]
J --> L[service_availability]
J --> M[database_alerts]
J --> N[agent_performance]
J --> O[knowledge_base_alerts]
J --> P[execution_engine_alerts]
J --> Q[business_metrics]
J --> R[celery_alerts]
A --> S[Alertmanager]
```

**图表来源**
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml)
- [alert_rules.yml](file://monitoring/prometheus/alert_rules.yml)

## 详细组件分析
### 抓取任务定义
每个抓取任务通过`job_name`标识，配置了目标服务的地址、抓取路径、抓取间隔和超时时间。例如，`ai-operation-backend`任务配置如下：
```yaml
- job_name: 'ai-operation-backend'
  static_configs:
    - targets: ['backend:9090']
  metrics_path: '/metrics'
  scrape_interval: 5s
  scrape_timeout: 5s
```

### 服务发现机制
当前配置使用静态配置（`static_configs`）来定义目标服务的地址。未来可以扩展为使用服务发现机制，如Consul、DNS等。

### 采集间隔与超时设置
采集间隔（`scrape_interval`）和超时时间（`scrape_timeout`）根据服务的性能和重要性进行配置。例如，后端服务的采集间隔为5秒，而业务指标的采集间隔为30秒。

### 告警规则分析
告警规则通过PromQL表达式定义，评估周期（`for`）和严重级别（`labels.severity`）根据告警的紧急程度进行设置。例如，CPU使用率过高的告警规则如下：
```yaml
- alert: HighCPUUsage
  expr: 100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 80
  for: 2m
  labels:
    severity: warning
  annotations:
    summary: "服务器 CPU 使用率过高"
    description: "服务器 {{ $labels.instance }} CPU 使用率超过 80%，当前值: {{ $value }}%"
```

**章节来源**
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml#L60-L132)
- [alert_rules.yml](file://monitoring/prometheus/alert_rules.yml#L0-L236)

## 依赖分析
Prometheus依赖于多个服务组件，如后端服务、数据库、缓存、向量数据库等。这些服务组件通过暴露`/metrics`端点提供监控数据。Prometheus通过配置文件中的`scrape_configs`定义了这些依赖关系。

```mermaid
graph TD
A[Prometheus] --> B[ai-operation-backend]
A --> C[postgres]
A --> D[redis]
A --> E[qdrant]
A --> F[nginx]
A --> G[node-exporter]
A --> H[celery-exporter]
B --> I[backend:9090]
C --> J[postgres-exporter:9187]
D --> K[redis-exporter:9121]
E --> L[qdrant:6333]
F --> M[nginx-exporter:9113]
G --> N[node-exporter:9100]
H --> O[celery-exporter:9540]
```

**图表来源**
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml)
- [docker-compose.yml](file://docker-compose.yml)

## 性能考虑
Prometheus的性能受抓取间隔、目标数量和存储策略的影响。建议根据实际需求调整抓取间隔，避免过于频繁的抓取导致性能问题。同时，合理配置存储策略，确保监控数据的长期保存。

## 故障排除指南
### 配置验证
使用`promtool`工具验证配置文件的正确性：
```bash
promtool check config monitoring/prometheus/prometheus.yml
```

### 热加载
修改配置文件后，可以通过发送`SIGHUP`信号或调用`/-/reload`端点实现热加载：
```bash
curl -X POST http://localhost:9090/-/reload
```

### 常见配置错误
- 目标服务地址错误
- 抓取路径错误
- 抓取间隔过短
- 告警规则表达式错误

**章节来源**
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml)
- [alert_rules.yml](file://monitoring/prometheus/alert_rules.yml)

## 结论
本文档详细介绍了智能运维系统的Prometheus监控配置，涵盖了全局配置、抓取任务、服务发现、采集间隔、超时设置和告警规则。通过合理的配置和管理，可以有效监控系统的运行状态，及时发现和解决问题。

## 附录
### 配置文件示例
#### prometheus.yml
```yaml
# Prometheus 配置文件
# 智能运维系统监控配置

global:
  scrape_interval: 15s       # 默认抓取间隔
  evaluation_interval: 15s   # 规则评估间隔
  external_labels:
    monitor: 'ai-operation-monitor'

# 规则文件配置
rule_files:
  - "alert_rules.yml"

# 告警管理器配置
alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - alertmanager:9093

# 抓取配置
scrape_configs:
  # Prometheus 自监控
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']

  # AI Operation 后端服务监控
  - job_name: 'ai-operation-backend'
    static_configs:
      - targets: ['backend:9090']
    metrics_path: '/metrics'
    scrape_interval: 5s
    scrape_timeout: 5s

  # PostgreSQL 数据库监控
  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres-exporter:9187']
    scrape_interval: 10s

  # Redis 监控
  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']
    scrape_interval: 10s

  # Qdrant 向量数据库监控
  - job_name: 'qdrant'
    static_configs:
      - targets: ['qdrant:6333']
    metrics_path: '/metrics'
    scrape_interval: 10s

  # Nginx 监控
  - job_name: 'nginx'
    static_configs:
      - targets: ['nginx-exporter:9113']
    scrape_interval: 10s

  # 系统资源监控 (Node Exporter)
  - job_name: 'node'
    static_configs:
      - targets: ['node-exporter:9100']
    scrape_interval: 5s

  # Celery 任务队列监控
  - job_name: 'celery'
    static_configs:
      - targets: ['celery-exporter:9540']
    scrape_interval: 10s

  # 智能体性能监控
  - job_name: 'agents'
    static_configs:
      - targets: ['backend:9090']
    metrics_path: '/metrics/agents'
    scrape_interval: 5s

  # 知识库性能监控
  - job_name: 'knowledge-base'
    static_configs:
      - targets: ['backend:9090']
    metrics_path: '/metrics/knowledge'
    scrape_interval: 10s

  # 会话管理监控
  - job_name: 'session-management'
    static_configs:
      - targets: ['backend:9090']
    metrics_path: '/metrics/sessions'
    scrape_interval: 10s

  # HTTP 执行引擎监控
  - job_name: 'execution-engine'
    static_configs:
      - targets: ['backend:9090']
    metrics_path: '/metrics/execution'
    scrape_interval: 5s

  # 模拟网管系统监控
  - job_name: 'mock-network-service'
    static_configs:
      - targets: ['mock_network_service:8080']
    metrics_path: '/metrics'
    scrape_interval: 10s

  # 模拟服务器监控服务
  - job_name: 'mock-server-service'
    static_configs:
      - targets: ['mock_server_service:8081']
    metrics_path: '/metrics'
    scrape_interval: 10s

  # 模拟安全监控服务
  - job_name: 'mock-security-service'
    static_configs:
      - targets: ['mock_security_service:8082']
    metrics_path: '/metrics'
    scrape_interval: 10s

  # Elasticsearch 监控
  - job_name: 'elasticsearch'
    static_configs:
      - targets: ['elasticsearch-exporter:9114']
    scrape_interval: 15s

  # 业务指标监控
  - job_name: 'business-metrics'
    static_configs:
      - targets: ['backend:9090']
    metrics_path: '/metrics/business'
    scrape_interval: 30s
```

#### alert_rules.yml
```yaml
# Prometheus 告警规则配置
# 智能运维系统告警规则

groups:
  # 系统资源告警
  - name: system_alerts
    rules:
      # CPU 使用率过高
      - alert: HighCPUUsage
        expr: 100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 80
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "服务器 CPU 使用率过高"
          description: "服务器 {{ $labels.instance }} CPU 使用率超过 80%，当前值: {{ $value }}%"

      # 内存使用率过高
      - alert: HighMemoryUsage
        expr: (1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100 > 85
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "服务器内存使用率过高"
          description: "服务器 {{ $labels.instance }} 内存使用率超过 85%，当前值: {{ $value }}%"

      # 磁盘空间不足
      - alert: LowDiskSpace
        expr: (1 - (node_filesystem_avail_bytes / node_filesystem_size_bytes)) * 100 > 90
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "磁盘空间不足"
          description: "服务器 {{ $labels.instance }} 磁盘 {{ $labels.mountpoint }} 使用率超过 90%"

  # 服务可用性告警
  - name: service_availability
    rules:
      # 服务下线告警
      - alert: ServiceDown
        expr: up == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "服务不可用"
          description: "服务 {{ $labels.job }} 实例 {{ $labels.instance }} 已下线"

      # AI Operation 后端服务响应时间过长
      - alert: HighResponseTime
        expr: http_request_duration_seconds{quantile="0.95", job="ai-operation-backend"} > 2
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "后端服务响应时间过长"
          description: "AI Operation 后端服务 95% 响应时间超过 2秒，当前值: {{ $value }}秒"

      # HTTP 错误率过高
      - alert: HighErrorRate
        expr: (rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m])) * 100 > 5
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "HTTP 错误率过高"
          description: "服务 {{ $labels.job }} HTTP 5xx 错误率超过 5%，当前值: {{ $value }}%"

  # 数据库监控告警
  - name: database_alerts
    rules:
      # PostgreSQL 连接数过多
      - alert: PostgreSQLTooManyConnections
        expr: pg_stat_database_numbackends / pg_settings_max_connections * 100 > 80
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "PostgreSQL 连接数过多"
          description: "PostgreSQL 连接数使用率超过 80%，当前值: {{ $value }}%"

      # Redis 内存使用率过高
      - alert: RedisHighMemoryUsage
        expr: redis_memory_used_bytes / redis_memory_max_bytes * 100 > 90
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "Redis 内存使用率过高"
          description: "Redis 内存使用率超过 90%，当前值: {{ $value }}%"

      # 数据库响应时间过长
      - alert: DatabaseSlowQueries
        expr: pg_stat_database_blk_read_time / pg_stat_database_blks_read > 10
        for: 3m
        labels:
          severity: warning
        annotations:
          summary: "数据库查询响应缓慢"
          description: "PostgreSQL 平均查询时间超过 10ms"

  # 智能体性能告警
  - name: agent_performance
    rules:
      # 智能体响应时间过长
      - alert: AgentSlowResponse
        expr: agent_operation_duration_seconds{quantile="0.95"} > 5
        for: 3m
        labels:
          severity: warning
        annotations:
          summary: "智能体响应时间过长"
          description: "智能体 {{ $labels.agent_type }} 95% 响应时间超过 5秒"

      # 智能体错误率过高
      - alert: AgentHighErrorRate
        expr: (rate(agent_operations_total{status="error"}[5m]) / rate(agent_operations_total[5m])) * 100 > 10
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "智能体错误率过高"
          description: "智能体 {{ $labels.agent_type }} 错误率超过 10%，当前值: {{ $value }}%"

      # 智能体并发会话数过多
      - alert: TooManyConcurrentSessions
        expr: active_sessions_count > 80
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "并发会话数过多"
          description: "当前活跃会话数: {{ $value }}，接近系统限制"

  # 知识库性能告警
  - name: knowledge_base_alerts
    rules:
      # 知识库搜索响应时间过长
      - alert: KnowledgeSearchSlow
        expr: knowledge_search_duration_seconds{quantile="0.95"} > 3
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "知识库搜索响应缓慢"
          description: "知识库搜索 95% 响应时间超过 3秒"

      # 向量数据库连接异常
      - alert: QdrantConnectionIssue
        expr: qdrant_collections_total == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "向量数据库连接异常"
          description: "Qdrant 向量数据库无法正常访问"

  # 执行引擎告警
  - name: execution_engine_alerts
    rules:
      # HTTP 请求超时率过高
      - alert: HighHTTPTimeoutRate
        expr: (rate(http_execution_total{status="timeout"}[5m]) / rate(http_execution_total[5m])) * 100 > 15
        for: 3m
        labels:
          severity: warning
        annotations:
          summary: "HTTP 请求超时率过高"
          description: "HTTP 执行引擎超时率超过 15%，当前值: {{ $value }}%"

      # 命令执行失败率过高
      - alert: HighCommandFailureRate
        expr: (rate(command_execution_total{status="failed"}[5m]) / rate(command_execution_total[5m])) * 100 > 20
        for: 3m
        labels:
          severity: warning
        annotations:
          summary: "命令执行失败率过高"
          description: "命令执行失败率超过 20%，当前值: {{ $value }}%"

  # 业务指标告警
  - name: business_metrics
    rules:
      # 故障诊断成功率过低
      - alert: LowDiagnosisSuccessRate
        expr: (rate(diagnosis_operations_total{status="success"}[10m]) / rate(diagnosis_operations_total[10m])) * 100 < 85
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "故障诊断成功率过低"
          description: "故障诊断成功率低于 85%，当前值: {{ $value }}%"

      # 用户满意度评分过低
      - alert: LowUserSatisfaction
        expr: avg_over_time(user_satisfaction_score[1h]) < 3.5
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "用户满意度评分过低"
          description: "最近1小时用户满意度评分低于 3.5分，当前值: {{ $value }}"

      # 处置报告生成失败率过高
      - alert: HighReportGenerationFailure
        expr: (rate(report_generation_total{status="failed"}[10m]) / rate(report_generation_total[10m])) * 100 > 10
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "处置报告生成失败率过高"
          description: "处置报告生成失败率超过 10%，当前值: {{ $value }}%"

  # Celery 任务队列告警
  - name: celery_alerts
    rules:
      # 任务队列积压过多
      - alert: CeleryQueueBacklog
        expr: celery_queue_length > 100
        for: 3m
        labels:
          severity: warning
        annotations:
          summary: "Celery 任务队列积压"
          description: "Celery 队列中待处理任务超过 100个，当前值: {{ $value }}"

      # 任务失败率过高
      - alert: CeleryHighFailureRate
        expr: (rate(celery_task_total{state="FAILURE"}[5m]) / rate(celery_task_total[5m])) * 100 > 15
        for: 3m
        labels:
          severity: warning
        annotations:
          summary: "Celery 任务失败率过高"
          description: "Celery 任务失败率超过 15%，当前值: {{ $value }}%"
```

**章节来源**
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml)
- [alert_rules.yml](file://monitoring/prometheus/alert_rules.yml)