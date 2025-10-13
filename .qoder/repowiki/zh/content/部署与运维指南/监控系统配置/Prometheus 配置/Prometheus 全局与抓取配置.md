# Prometheus 全局与抓取配置

<cite>
**Referenced Files in This Document**   
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml)
- [datasources.yml](file://monitoring/grafana/provisioning/datasources/datasources.yml)
- [ai_operation_dashboard.json](file://monitoring/grafana/dashboards/ai_operation_dashboard.json)
- [metrics.py](file://backend/app/middleware/metrics.py)
- [main.py](file://backend/app/main.py)
- [config.py](file://backend/app/core/config.py)
</cite>

## 目录
1. [全局配置详解](#全局配置详解)
2. [抓取任务配置](#抓取任务配置)
3. [Grafana 仪表盘集成](#grafana-仪表盘集成)
4. [后端服务指标实现](#后端服务指标实现)
5. [常见配置问题排查](#常见配置问题排查)

## 全局配置详解

Prometheus 的全局配置定义了监控系统的默认行为和基础参数。在 `prometheus.yml` 文件中，`global` 部分的配置对所有抓取任务产生影响。

**Section sources**
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml#L4-L8)

### scrape_interval（抓取间隔）

`scrape_interval: 15s` 定义了 Prometheus 从目标端点抓取指标的默认频率。该值设置为15秒，意味着 Prometheus 每15秒会向所有未明确指定抓取间隔的监控目标发起一次 `/metrics` 请求。

此参数的取值需要在监控精度和系统负载之间进行权衡。较短的间隔（如5秒）能提供更实时的监控数据，但会增加被监控服务的负载和 Prometheus 自身的资源消耗。较长的间隔（如30秒或1分钟）则会降低系统开销，但可能错过短暂的性能波动。

### evaluation_interval（评估间隔）

`evaluation_interval: 15s` 设置了 Prometheus 评估告警规则和记录规则的频率。此值通常与 `scrape_interval` 保持一致，以确保规则评估与指标采集同步。

### external_labels（外部标签）

`external_labels` 用于为所有采集的指标添加全局标签。在本配置中，`monitor: 'ai-operation-monitor'` 标签将被附加到所有时间序列上。这在多实例部署或集群环境中非常有用，可以轻松区分来自不同 Prometheus 实例的数据。

## 抓取任务配置

`scrape_configs` 部分定义了 Prometheus 需要监控的具体目标。每个 `job_name` 代表一个独立的抓取任务，负责从一组目标收集指标。

**Section sources**
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml#L15-L132)

### 核心抓取任务

配置文件中定义了多个关键服务的抓取任务，涵盖了系统的各个组件：

- **`ai-operation-backend`**: 监控 AI 运维系统的核心后端服务，抓取间隔为5秒，指标路径为 `/metrics`。
- **`postgres`**: 通过 `postgres-exporter` 收集 PostgreSQL 数据库的性能指标。
- **`redis`**: 通过 `redis-exporter` 监控 Redis 缓存服务。
- **`qdrant`**: 监控 Qdrant 向量数据库的运行状态。
- **`node`**: 使用 Node Exporter 监控主机的 CPU、内存、磁盘等系统资源。

### 高级抓取配置

除了基本的 `job_name` 和 `targets`，抓取任务还支持更精细的配置：

#### metrics_path（指标路径）

`metrics_path` 参数指定了获取指标的 HTTP 路径。例如，`ai-operation-backend` 任务的 `metrics_path: '/metrics'` 明确指示 Prometheus 从 `http://backend:9090/metrics` 获取数据。对于某些服务，可能需要自定义路径，如 `/metrics/agents` 用于专门的智能体性能监控。

#### scrape_timeout（抓取超时）

`scrape_timeout` 定义了单次抓取操作的最长等待时间。虽然在本配置中未显式设置（使用默认值），但这是一个重要的安全机制，防止 Prometheus 因某个响应缓慢的目标而阻塞。

#### 静态目标与服务发现

当前配置主要使用 `static_configs` 进行静态目标配置，即直接在配置文件中列出目标地址。对于动态环境，可以替换为服务发现机制（如基于 Consul、Kubernetes 或 DNS 的服务发现），以自动发现和监控新启动的服务实例。

```mermaid
graph TD
A[Prometheus Server] --> B[Backend Service]
A --> C[PostgreSQL Exporter]
A --> D[Redis Exporter]
A --> E[Node Exporter]
A --> F[Qdrant]
A --> G[NGINX Exporter]
B --> H[Metrics Endpoint /metrics]
C --> I[Database Metrics]
D --> J[Redis Metrics]
E --> K[System Metrics]
F --> L[Vector DB Metrics]
G --> M[Web Server Metrics]
style A fill:#4CAF50,stroke:#388E3C
style B fill:#2196F3,stroke:#1976D2
style C fill:#FF9800,stroke:#F57C00
style D fill:#9C27B0,stroke:#7B1FA2
style E fill:#607D8B,stroke:#455A64
style F fill:#00BCD4,stroke:#0097A7
style G fill:#E91E63,stroke:#C2185B
```

**Diagram sources**
- [prometheus.yml](file://monitoring/prometheus/prometheus.yml#L15-L132)

## Grafana 仪表盘集成

Prometheus 采集的指标通过 Grafana 进行可视化展示。`datasources.yml` 配置了 Grafana 的数据源，而 `ai_operation_dashboard.json` 定义了具体的仪表盘布局和查询。

**Section sources**
- [datasources.yml](file://monitoring/grafana/provisioning/datasources/datasources.yml#L1-L44)
- [ai_operation_dashboard.json](file://monitoring/grafana/dashboards/ai_operation_dashboard.json#L1-L388)

### 数据源配置

`datasources.yml` 将 Prometheus 配置为默认数据源，其 URL 指向 `http://prometheus:9090`，与 `prometheus.yml` 中的监听地址一致。

### 仪表盘关联

Grafana 仪表盘中的每个面板都通过 PromQL 查询语句与 Prometheus 指标关联。例如：

- **API 请求速率**: 使用 `rate(http_requests_total[5m])` 计算每分钟的请求数。
- **响应时间分布**: 使用 `histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))` 计算95%分位的响应时间。
- **错误率监控**: 使用 `(rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m])) * 100` 计算5xx错误率。

这些查询直接引用了后端服务暴露的指标名称，实现了从数据采集到可视化的完整链路。

## 后端服务指标实现

后端服务通过 `metrics.py` 中间件实现了指标的暴露，这是整个监控体系的数据源头。

**Section sources**
- [metrics.py](file://backend/app/middleware/metrics.py#L1-L309)
- [main.py](file://backend/app/main.py#L1-L214)

### 指标中间件

`MetricsMiddleware` 是一个 FastAPI 中间件，它在每个 HTTP 请求的生命周期中自动收集性能数据，包括：

- **请求计数器**: `requests_total`，`requests_get_total` 等。
- **响应时间**: `request_duration_all_avg`，`request_duration_{path}_avg` 等。

### 指标端点

`HealthCheckMiddleware` 提供了 `/metrics` 端点，该端点调用 `MetricsCollector.get_prometheus_metrics()` 方法，将内部收集的指标转换为 Prometheus 可读的文本格式。

### 配置集成

在 `main.py` 中，通过 `app.add_middleware(metrics_middleware.__class__, collector=metrics_middleware.collector)` 将指标中间件注册到 FastAPI 应用中，确保所有请求都被监控。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant Prometheus as "Prometheus"
participant Backend as "后端服务"
participant Metrics as "MetricsCollector"
Client->>Backend : HTTP 请求
Backend->>Metrics : 开始计时
Backend->>Backend : 处理业务逻辑
Backend->>Metrics : 记录完成指标
Backend-->>Client : 返回响应
Prometheus->>Backend : GET /metrics
Backend->>Metrics : 获取指标摘要
Metrics-->>Backend : 返回Prometheus格式指标
Backend-->>Prometheus : 200 OK + 指标文本
```

**Diagram sources**
- [metrics.py](file://backend/app/middleware/metrics.py#L1-L309)
- [main.py](file://backend/app/main.py#L1-L214)

## 常见配置问题排查

### 目标无法连接

**现象**: Prometheus Web UI 的 "Targets" 页面显示目标状态为 "DOWN"。

**排查步骤**:
1. 检查目标服务是否正常运行。
2. 确认 `targets` 地址和端口是否正确。
3. 在 Prometheus 容器内使用 `curl` 命令测试连通性，例如 `curl http://backend:9090/metrics`。
4. 检查网络策略或防火墙是否阻止了连接。

### 指标路径错误

**现象**: 目标状态为 "UP"，但无任何指标数据。

**排查步骤**:
1. 确认 `metrics_path` 配置与服务实际暴露的路径一致。
2. 直接访问 `http://<target>:<port><metrics_path>` 验证端点是否返回有效的 Prometheus 格式指标。
3. 检查服务日志，确认指标中间件已正确加载。

### 配置热重载

修改 `prometheus.yml` 后，需要向 Prometheus 进程发送 `SIGHUP` 信号或调用 `/-/reload` 端点来重新加载配置，而无需重启服务。