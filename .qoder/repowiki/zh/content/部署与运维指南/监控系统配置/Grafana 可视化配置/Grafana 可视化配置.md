# Grafana 可视化配置

<cite>
**本文档引用文件**  
- [datasources.yml](file://monitoring/grafana/provisioning/datasources/datasources.yml)
- [ai_operation_dashboard.json](file://monitoring/grafana/dashboards/ai_operation_dashboard.json)
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml)
- [alert_rules.yml](file://monitoring/prometheus/alert_rules.yml)
- [docker-compose.yml](file://docker-compose.yml)
</cite>

## 目录
1. [数据源自动注入配置](#数据源自动注入配置)  
2. [仪表盘结构解析](#仪表盘结构解析)  
3. [核心指标说明](#核心指标说明)  
4. [从零搭建仪表盘步骤](#从零搭建仪表盘步骤)  
5. [告警面板集成](#告警面板集成)  
6. [多环境仪表盘管理实践](#多环境仪表盘管理实践)  
7. [截图建议](#截图建议)

## 数据源自动注入配置

Grafana 数据源通过 `datasources.yml` 文件实现自动化配置注入，确保在容器启动时自动注册所需数据源，无需手动添加。

### Prometheus 数据源配置
Prometheus 是系统的核心监控数据源，用于采集各项性能指标。

```yaml
# Prometheus 数据源
- name: Prometheus
  type: prometheus
  access: proxy
  url: http://prometheus:9090
  isDefault: true
  editable: true
  jsonData:
    timeInterval: "15s"
    queryTimeout: "60s"
    httpMethod: GET
  version: 1
```

- **URL**: `http://prometheus:9090`，指向 Prometheus 服务容器。
- **访问模式 (access)**: `proxy`，表示 Grafana 作为代理转发请求，避免跨域问题，提升安全性。
- **认证方式**: 通过 Docker 网络内部通信，无需额外认证。若需安全访问，可在 `docker-compose.yml` 中配置环境变量或使用 Bearer Token。
- **默认数据源**: `isDefault: true`，新面板将默认使用此数据源。
- **可编辑性**: `editable: true`，允许在 Grafana UI 中修改配置。
- **查询超时**: `queryTimeout: "60s"`，防止慢查询阻塞。

### 其他数据源
系统还配置了 Elasticsearch 和 PostgreSQL 数据源，用于日志和业务数据查询。

- **Elasticsearch**: 用于查询 Logstash 收集的日志，索引模式为 `logstash-*`。
- **PostgreSQL**: 用于查询业务数据库 `ai_operation`，用户名为 `ai_user`，密码通过 `secureJsonData` 加密存储。

**Section sources**
- [datasources.yml](file://monitoring/grafana/provisioning/datasources/datasources.yml#L1-L44)

## 仪表盘结构解析

`ai_operation_dashboard.json` 定义了名为“智能运维系统 - 综合监控仪表盘”的完整布局，包含 13 个面板，分为系统概览、性能监控、错误分析和业务指标四大区域。

### 仪表盘元数据
```json
{
  "title": "智能运维系统 - 综合监控仪表盘",
  "tags": ["ai-operation", "monitoring"],
  "style": "dark",
  "timezone": "browser",
  "refresh": "30s",
  "time": {
    "from": "now-1h",
    "to": "now"
  }
}
```
- **刷新频率**: `30s`，每半分钟自动更新数据。
- **时间范围**: 默认显示最近一小时 (`now-1h`) 的数据。
- **时区**: `browser`，使用用户浏览器的本地时区。

### 面板布局
面板通过 `gridPos` 属性在 24 列网格中定位，形成清晰的视觉层次。

**Section sources**
- [ai_operation_dashboard.json](file://monitoring/grafana/dashboards/ai_operation_dashboard.json#L1-L55)

## 核心指标说明

各面板展示的关键指标如下：

### 系统与性能指标
| 面板名称 | 指标表达式 | 说明 |
| :--- | :--- | :--- |
| 系统概览 | `up` | 服务状态，1=在线，0=离线。 |
| 活跃会话数 | `active_sessions_count` | 当前正在处理的诊断会话数量。 |
| API 请求速率 | `rate(http_requests_total[5m]) * 60` | 每分钟的 HTTP 请求总数。 |
| 系统资源使用率 | `100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)` | CPU 使用率；`(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100` | 内存使用率。 |
| HTTP 请求趋势 | `rate(http_requests_total[5m])` | 按请求方法和状态码分组的每秒请求数。 |
| 响应时间分布 | `histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))` | P95 响应时间，反映大多数请求的延迟水平。 |
| 智能体性能指标 | `rate(agent_operations_total[5m])` | 按智能体类型和状态分组的每秒操作数，反映智能体调用分布。 |
| 缓存性能 | `redis_memory_used_bytes / redis_memory_max_bytes * 100` | Redis 内存使用率，间接反映缓存命中情况。 |
| Celery 任务队列状态 | `celery_queue_length` | Kafka 队列长度，监控任务积压情况。 |

### 业务与错误指标
| 面板名称 | 指标表达式 | 说明 |
| :--- | :--- | :--- |
| 错误率监控 | `(rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m])) * 100` | HTTP 5xx 错误率；`(rate(agent_operations_total{status="error"}[5m]) / rate(agent_operations_total[5m])) * 100` | 智能体错误率。 |
| 业务指标概览 | `increase(diagnosis_operations_total[1h])` | 过去一小时的诊断操作总数；`avg_over_time(user_satisfaction_score[1h])` | 用户满意度平均分。 |

**Section sources**
- [ai_operation_dashboard.json](file://monitoring/grafana/dashboards/ai_operation_dashboard.json#L51-L336)

## 从零搭建仪表盘步骤

### 1. 添加数据源
1. 登录 Grafana (默认地址: `http://localhost:3001`)。
2. 点击左侧齿轮图标进入 **Configuration (配置)** > **Data Sources (数据源)**。
3. 点击 **Add data source (添加数据源)**。
4. 选择 **Prometheus**。
5. 在 **HTTP** 部分，将 **URL** 设置为 `http://prometheus:9090`。
6. 将 **Access (访问)** 设置为 `Server (proxy)`。
7. 点击 **Save & Test (保存并测试)**，确保连接成功。

### 2. 导入仪表盘 JSON
1. 点击左侧加号图标，选择 **Import (导入)**。
2. 在 **Import via panel json** 区域，粘贴 `ai_operation_dashboard.json` 文件的全部内容。
3. 点击 **Load (加载)**。
4. 在 **Options** 中，选择已创建的 **Prometheus** 数据源。
5. 点击 **Import (导入)**。

### 3. 设置变量（可选）
该仪表盘未使用模板变量，所有查询均为静态。如需添加变量（如服务名、环境），可在导入后通过仪表盘设置进行配置。

### 4. 调整时间范围
在 Grafana 顶部的时间选择器中，可根据需要调整时间范围，例如：
- **Last 5 minutes**: 快速查看最新状态。
- **Last 24 hours**: 分析全天趋势。
- **Custom range**: 自定义时间区间。

**Section sources**
- [ai_operation_dashboard.json](file://monitoring/grafana/dashboards/ai_operation_dashboard.json#L1-L388)
- [datasources.yml](file://monitoring/grafana/provisioning/datasources/datasources.yml#L1-L44)

## 告警面板集成

Grafana 的告警功能与 Prometheus 的告警规则 (`alert_rules.yml`) 紧密集成。

### Prometheus 告警规则
`alert_rules.yml` 定义了多个告警组，例如：
- **HighCPUUsage**: CPU 使用率超过 80% 持续 2 分钟。
- **AgentHighErrorRate**: 智能体错误率超过 10% 持续 2 分钟。
- **CeleryQueueBacklog**: Celery 队列长度超过 100 个任务持续 3 分钟。

### 在 Grafana 中查看告警
1. 在 Grafana 左侧导航栏，点击 **Alerting (告警)**。
2. 可以看到所有由 Prometheus 发送的活动告警。
3. 点击告警可查看其触发的面板和详细信息。

### 创建基于面板的告警（可选）
也可直接在 Grafana 面板上创建告警：
1. 编辑一个面板。
2. 切换到 **Alert (告警)** 选项卡。
3. 配置告警条件、评估周期和通知渠道。

**Section sources**
- [alert_rules.yml](file://monitoring/prometheus/alert_rules.yml#L1-L236)
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml#L1-L132)

## 多环境仪表盘管理实践

为管理开发、测试、生产等不同环境，推荐以下实践：

### 1. 使用环境变量
在 `docker-compose.yml` 中，为不同环境使用不同的配置文件，如 `docker-compose.dev.yml` 和 `docker-compose.prod.yml`。通过环境变量覆盖数据源 URL。

### 2. 仪表盘版本控制
将 `ai_operation_dashboard.json` 文件纳入 Git 版本控制。每次修改仪表盘后，从 Grafana 导出 JSON 并提交，确保配置可追溯。

### 3. 数据源命名区分
为不同环境的数据源命名，例如 `Prometheus-Dev`、`Prometheus-Prod`。在导入仪表盘时，选择对应环境的数据源。

### 4. 仪表盘标签
在仪表盘的 `tags` 字段中添加环境标签，例如 `"dev"`、`"prod"`，便于在 Grafana 中筛选。

**Section sources**
- [docker-compose.yml](file://docker-compose.yml#L1-L481)
- [ai_operation_dashboard.json](file://monitoring/grafana/dashboards/ai_operation_dashboard.json#L1-L55)

## 截图建议

为有效展示系统状态，建议按以下场景进行截图：
1. **系统概览**: 包含“系统概览”、“活跃会话数”、“API 请求速率”和“系统资源使用率”四个面板，展示整体健康状况。
2. **性能瓶颈分析**: 包含“HTTP 请求趋势”、“响应时间分布”和“错误率监控”，用于分析性能下降原因。
3. **智能体运行状态**: 包含“智能体性能指标”、“知识库查询性能”和“缓存性能”，监控核心 AI 组件。
4. **任务队列监控**: 包含“Celery 任务队列状态”面板，重点关注队列长度是否持续增长。