# Grafana 仪表盘结构解析

<cite>
**本文档引用文件**  
- [ai_operation_dashboard.json](file://monitoring/grafana/dashboards/ai_operation_dashboard.json)
- [datasources.yml](file://monitoring/grafana/provisioning/datasources/datasources.yml)
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml)
- [alert_rules.yml](file://monitoring/prometheus/alert_rules.yml)
- [producer.py](file://backend/app/services/queue/producer.py)
- [queue.py](file://backend/app/api/v1/queue.py)
</cite>

## 目录
1. [仪表盘元信息与变量定义](#仪表盘元信息与变量定义)
2. [核心性能指标面板解析](#核心性能指标面板解析)
3. [面板类型选择依据](#面板类型选择依据)
4. [告警规则与通知机制](#告警规则与通知机制)
5. [多环境同步与版本管理](#多环境同步与版本管理)

## 仪表盘元信息与变量定义

智能运维系统综合监控仪表盘的元信息定义在 `ai_operation_dashboard.json` 文件中，包含以下关键配置：

- **标题**：`"智能运维系统 - 综合监控仪表盘"`，明确标识系统用途和监控范围
- **刷新间隔**：`"30s"`，每30秒自动刷新一次数据，确保监控实时性
- **时区设置**：`"browser"`，使用浏览器本地时区显示时间，提升用户体验
- **主题风格**：`"dark"`，采用深色主题，适合长时间监控场景
- **时间范围**：默认为`"now-1h"`到`"now"`，展示最近一小时的监控数据

仪表盘通过Prometheus数据源获取指标数据，其配置在 `datasources.yml` 中定义。主要数据源包括：
- **Prometheus**：作为默认数据源，用于采集系统、服务和应用指标
- **Elasticsearch**：用于日志查询，索引模式为`"logstash-*"`
- **PostgreSQL**：用于业务数据查询，连接到`ai_operation`数据库

**Section sources**
- [ai_operation_dashboard.json](file://monitoring/grafana/dashboards/ai_operation_dashboard.json#L1-L15)
- [datasources.yml](file://monitoring/grafana/provisioning/datasources/datasources.yml#L1-L44)

## 核心性能指标面板解析

### 每秒诊断请求数（QPS）与API请求速率
面板ID为3的"API 请求速率"使用`stat`类型面板，通过PromQL表达式`rate(http_requests_total[5m]) * 60`计算每分钟的HTTP请求数，单位为`reqps`。该指标反映系统整体负载和用户活跃度。

### 平均响应延迟
面板ID为6的"响应时间分布"使用`graph`类型面板，通过`histogram_quantile`函数计算不同百分位的响应时间：
- 50%响应时间（中位数）
- 95%响应时间（高延迟请求）
- 99%响应时间（极端延迟请求）

该面板帮助识别系统性能瓶颈和异常延迟。

### 智能体调用次数分布
面板ID为7的"智能体性能指标"使用`graph`类型面板，通过`rate(agent_operations_total[5m])`计算每秒智能体操作数。`legendFormat`中的`{{agent_type}} - {{status}}`实现动态变量替换，可区分不同类型的智能体（如诊断、执行、知识等）及其状态（成功、失败）。

### Redis缓存命中率
面板ID为13的"缓存性能"监控Redis使用情况，包含两个指标：
- `rate(redis_commands_total[5m])`：每秒Redis命令执行速率
- `redis_memory_used_bytes / redis_memory_max_bytes * 100`：Redis内存使用率百分比

虽然未直接显示缓存命中率，但可通过`redis_commands_total`和`redis_keyspace_hits/misses`等指标组合计算。

### Kafka任务队列积压情况
面板ID为12的"Celery 任务队列状态"监控异步任务队列，包含：
- `celery_queue_length`：队列中待处理任务数量，反映任务积压情况
- `rate(celery_task_total[5m])`：任务处理速率，按状态（成功、失败）分类

该面板有效监控后台任务处理能力。

### LLM调用成功率
虽然仪表盘未直接显示LLM调用成功率，但可通过智能体错误率间接反映。面板ID为10的"错误率监控"中，`rate(agent_operations_total{status="error"}[5m]) / rate(agent_operations_total[5m]) * 100`计算智能体操作错误率，其中包含LLM调用失败的情况。

### 其他关键指标
- **系统概览**（ID:1）：通过`up`指标监控服务可用性，0为离线，1为在线
- **活跃会话数**（ID:2）：监控`active_sessions_count`，反映当前用户连接数
- **系统资源使用率**（ID:4）：监控CPU和内存使用率，阈值分别为70%（黄色）、90%（红色）
- **HTTP请求趋势**（ID:5）：按HTTP方法和状态码展示请求速率
- **数据库性能**（ID:9）：监控PostgreSQL事务速率和活跃连接数
- **业务指标概览**（ID:11）：表格形式展示诊断操作数、知识查询数、HTTP执行数和用户满意度

**Section sources**
- [ai_operation_dashboard.json](file://monitoring/grafana/dashboards/ai_operation_dashboard.json#L100-L388)

## 面板类型选择依据

### 时间序列图（Graph）
用于展示随时间变化的趋势数据，如：
- HTTP请求趋势（ID:5）
- 响应时间分布（ID:6）
- 智能体性能指标（ID:7）
- 数据库性能（ID:9）
- 任务队列状态（ID:12）

**选择依据**：需要观察指标随时间的变化趋势、周期性或异常波动。

### 单值显示（Stat/Gauge）
用于展示关键的实时数值，如：
- 系统概览（ID:1）：使用`stat`类型显示服务状态
- 活跃会话数（ID:2）：使用`stat`类型显示当前会话数
- API请求速率（ID:3）：使用`stat`类型显示QPS
- 系统资源使用率（ID:4）：使用`gauge`类型显示CPU和内存使用率

**选择依据**：需要快速获取关键指标的当前值，特别是需要与阈值比较的场景。

### 表格（Table）
用于展示多维度的汇总数据，如：
- 业务指标概览（ID:11）：展示诊断操作数、知识查询数等业务指标

**选择依据**：需要并列比较多个相关指标，或展示带有标签的多维数据。

### 错误率监控（Graph）
使用双Y轴图表同时展示多个百分比指标，如：
- 4xx、5xx错误率和智能体错误率（ID:10）

**选择依据**：需要在同一图表中比较多个相关但量纲相同的指标。

**Section sources**
- [ai_operation_dashboard.json](file://monitoring/grafana/dashboards/ai_operation_dashboard.json#L1-L388)

## 告警规则与通知机制

### 告警规则配置
告警规则定义在 `alert_rules.yml` 文件中，由Prometheus Alertmanager管理。主要告警组包括：

- **系统资源告警**：CPU使用率>80%、内存使用率>85%、磁盘空间不足
- **服务可用性告警**：服务下线、后端响应时间过长、HTTP错误率过高
- **数据库监控告警**：PostgreSQL连接数过多、Redis内存使用率过高
- **智能体性能告警**：智能体响应时间过长、错误率过高、并发会话数过多
- **业务指标告警**：故障诊断成功率过低、用户满意度评分过低

例如，智能体错误率告警规则：
```yaml
- alert: AgentHighErrorRate
  expr: (rate(agent_operations_total{status="error"}[5m]) / rate(agent_operations_total[5m])) * 100 > 10
  for: 2m
  labels:
    severity: warning
  annotations:
    summary: "智能体错误率过高"
    description: "智能体 {{ $labels.agent_type }} 错误率超过 10%，当前值: {{ $value }}%"
```

### 告警通知渠道
系统通过Celery任务队列发送通知，相关代码在 `producer.py` 和 `queue.py` 中实现。`send_notification_task`方法用于发送通知任务到`notification-tasks`主题，支持多种通知类型和渠道。

通知渠道包括：
- WebSocket：实时推送告警信息到前端界面
- 其他渠道：通过`channel`参数指定，可扩展邮件、短信等

**Section sources**
- [alert_rules.yml](file://monitoring/prometheus/alert_rules.yml#L1-L236)
- [producer.py](file://backend/app/services/queue/producer.py#L118-L158)
- [queue.py](file://backend/app/api/v1/queue.py#L79-L105)

## 多环境同步与版本管理

### 仪表盘复用
`ai_operation_dashboard.json`文件可直接导入其他Grafana实例，实现仪表盘复用。通过`overwrite: true`配置，允许覆盖现有同名仪表盘。

### 版本管理实践
- 将`ai_operation_dashboard.json`纳入Git版本控制
- 使用语义化版本号管理仪表盘变更
- 在`schemaVersion`字段记录仪表盘结构版本
- 通过CI/CD管道自动部署仪表盘变更

### 多环境同步
- **开发环境**：使用独立的Prometheus和Grafana实例
- **测试环境**：定期同步生产环境仪表盘配置进行验证
- **生产环境**：通过自动化脚本同步经过验证的仪表盘配置

同步流程：
1. 在开发环境修改仪表盘
2. 导出JSON文件并提交到版本控制系统
3. 通过自动化测试验证告警规则
4. 在预发布环境部署并验证
5. 最终同步到生产环境

**Section sources**
- [ai_operation_dashboard.json](file://monitoring/grafana/dashboards/ai_operation_dashboard.json)
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml)
- [datasources.yml](file://monitoring/grafana/provisioning/datasources/datasources.yml)