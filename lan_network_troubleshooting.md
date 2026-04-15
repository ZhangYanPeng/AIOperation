# LAN网络故障排查手册

## 概述
局域网网络故障是运维中最常见的问题之一，需要系统性的排查方法。

## 常见故障类型

### 1. 连接问题
- 网线接触不良
- 交换机端口故障
- 网卡驱动问题

### 2. 配置问题
- IP地址冲突
- 子网掩码错误
- 网关配置错误

### 3. 硬件故障
- 网卡硬件故障
- 交换机故障
- 路由器问题

## 排查步骤

### Step 1: 物理层检查
```bash
# 检查网络接口状态
ifconfig -a
ip link show

# 检查网线连接
ethtool eth0
```

### Step 2: 网络层检查
```bash
# 检查IP配置
ip addr show
route -n

# 测试连通性
ping 8.8.8.8
ping gateway_ip
```

### Step 3: 应用层检查
```bash
# 检查DNS解析
nslookup google.com
dig google.com

# 检查端口连通性
telnet target_ip port
nc -zv target_ip port
```

## 解决方案

### 网络配置修复
```bash
# 重新配置网络接口
sudo ifconfig eth0 192.168.1.100 netmask 255.255.255.0
sudo route add default gw 192.168.1.1

# 重启网络服务
sudo systemctl restart networking
sudo service network restart
```

### 故障定位工具
- `tcpdump` - 数据包捕获
- `wireshark` - 网络分析
- `iperf3` - 带宽测试
- `mtr` - 路由跟踪

## 预防措施

1. 定期检查网络设备状态
2. 建立网络配置备份
3. 监控网络流量异常
4. 制定应急响应流程

此文档用于测试数据库并发访问优化。
