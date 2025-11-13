# BeeSearch 部署指南

## 概述

BeeSearch 是一个基于FastAPI的轻量级搜索服务，支持配置文件管理、远程分词服务和SSH部署。

## 特性

- 🚀 基于FastAPI的高性能API服务
- 📝 支持JSON/YAML配置文件管理
- 🔍 集成远程分词服务，节省本地资源
- 🚀 一键SSH部署脚本
- 📊 完整的系统服务管理
- 🔄 支持版本回滚
- 📋 详细的日志记录

## 快速开始

### 1. 基础配置

编辑 `config.json` 文件：

```json
{
    "app": {
        "title": "BeeSearch API",
        "description": "轻量级搜索服务",
        "version": "1.0.0",
        "host": "0.0.0.0",
        "port": 8000,
        "debug": false,
        "reload": false
    },
    "search": {
        "index_dir": "./whoosh_index",
        "write_batch_size": 100,
        "max_results": 1000,
        "default_per_page": 20,
        "max_per_page": 100
    },
    "analyzer": {
        "type": "remote",
        "remote_url": "http://your-remote-segmentation-service.com/segment",
        "timeout": 5
    },
    "logging": {
        "level": "INFO",
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        "file": "./logs/app.log"
    },
    "cors": {
        "allow_origins": ["*"],
        "allow_credentials": true,
        "allow_methods": ["*"],
        "allow_headers": ["*"]
    }
}
```

### 2. 本地测试

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python main.py

# 访问API文档
# http://localhost:8000/docs
```

### 3. 远程部署

#### 基础部署

```bash
# 完整部署（上传文件 + 安装依赖 + 启动服务）
./deploy.sh deploy -h your-server.com -u ubuntu

# 仅上传文件
./deploy.sh upload -h your-server.com -u ubuntu

# 仅安装依赖
./deploy.sh install -h your-server.com -u ubuntu

# 启动服务
./deploy.sh start -h your-server.com -u ubuntu
```

#### 高级选项

```bash
# 使用自定义端口
./deploy.sh deploy -h your-server.com -u ubuntu -p 2222

# 使用SSH密钥
./deploy.sh deploy -h your-server.com -u ubuntu -k ~/.ssh/id_rsa

# 自定义配置文件
./deploy.sh deploy -h your-server.com -u ubuntu -c production.json

# 自定义服务名称
./deploy.sh deploy -h your-server.com -u ubuntu -s myBeeSearch
```

### 4. 服务管理

```bash
# 查看服务状态
./deploy.sh status -h your-server.com -u ubuntu

# 查看日志
./deploy.sh logs -h your-server.com -u ubuntu

# 重启服务
./deploy.sh restart -h your-server.com -u ubuntu

# 停止服务
./deploy.sh stop -h your-server.com -u ubuntu
```

### 5. 版本管理

```bash
# 备份当前版本
./deploy.sh backup -h your-server.com -u ubuntu

# 回滚到上一个版本
./deploy.sh rollback -h your-server.com -u ubuntu
```

### 6. 配置更新

```bash
# 更新配置文件并重启服务
./deploy.sh config -h your-server.com -u ubuntu -c new-config.json
```

## 配置文件详解

### 应用配置 (app)

```json
{
    "app": {
        "title": "BeeSearch API",          // 应用标题
        "description": "轻量级搜索服务",    // 应用描述
        "version": "1.0.0",               // 版本号
        "host": "0.0.0.0",                // 监听地址
        "port": 8000,                      // 监听端口
        "debug": false,                    // 调试模式
        "reload": false                    // 自动重载
    }
}
```

### 搜索配置 (search)

```json
{
    "search": {
        "index_dir": "./whoosh_index",     // 索引目录
        "write_batch_size": 100,            // 批量写入大小
        "max_results": 1000,                // 最大搜索结果数
        "default_per_page": 20,             // 默认每页条数
        "max_per_page": 100                 // 最大每页条数
    }
}
```

### 分析器配置 (analyzer)

```json
{
    "analyzer": {
        "type": "remote",                   // 分析器类型: remote/local/standard
        "remote_url": "http://api.example.com/segment",  // 远程分词服务URL
        "timeout": 5                        // 超时时间(秒)
    }
}
```

### 日志配置 (logging)

```json
{
    "logging": {
        "level": "INFO",                    // 日志级别
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        "file": "./logs/app.log"            // 日志文件路径
    }
}
```

### CORS配置 (cors)

```json
{
    "cors": {
        "allow_origins": ["*"],             // 允许的源
        "allow_credentials": true,            // 允许凭证
        "allow_methods": ["*"],             // 允许的HTTP方法
        "allow_headers": ["*"]              // 允许的请求头
    }
}
```

## 远程分词服务

### 为什么使用远程分词？

1. **节省本地资源** - 分词计算在远程服务器进行
2. **统一分词标准** - 所有服务使用相同的分词算法
3. **易于维护** - 分词算法更新无需重新部署搜索服务
4. **水平扩展** - 可以部署多个分词服务实例

### 远程分词API

远程分词服务应该提供以下API：

```http
POST /segment
Content-Type: application/json

{
    "text": "需要分词的文本",
    "options": {
        "mode": "accurate"  // 分词模式: accurate/full/search
    }
}
```

响应格式：

```json
{
    "status": "success",
    "data": {
        "tokens": ["需要", "分词", "的", "文本"],
        "positions": [[0,2], [2,4], [4,5], [5,7]]
    }
}
```

### 配置远程分词

在 `config.json` 中配置：

```json
{
    "analyzer": {
        "type": "remote",
        "remote_url": "http://your-segmentation-service.com/segment",
        "timeout": 5
    }
}
```

## 部署脚本详解

### 命令结构

```bash
./deploy.sh [命令] [选项]
```

### 可用命令

| 命令 | 描述 |
|------|------|
| `deploy` | 完整部署流程 |
| `upload` | 仅上传文件 |
| `install` | 仅安装依赖 |
| `start` | 启动服务 |
| `stop` | 停止服务 |
| `restart` | 重启服务 |
| `status` | 查看状态 |
| `logs` | 查看日志 |
| `backup` | 备份当前版本 |
| `rollback` | 回滚到上一版本 |
| `config` | 更新配置 |

### 常用选项

| 选项 | 描述 | 默认值 |
|------|------|--------|
| `-h, --host` | 远程主机地址 | 必填 |
| `-u, --user` | 远程用户名 | 必填 |
| `-d, --dir` | 远程部署目录 | `/opt/beeSearch` |
| `-c, --config` | 本地配置文件 | `config.json` |
| `-s, --service` | 服务名称 | `beeSearch` |
| `-k, --key` | SSH私钥文件 | 无 |
| `-p, --port` | SSH端口 | `22` |
| `-v, --venv` | 虚拟环境目录 | `venv` |

## 最佳实践

### 1. 配置管理

- **环境分离** - 为不同环境创建不同的配置文件
- **敏感信息** - 不要在配置文件中存储密码等敏感信息
- **版本控制** - 将配置文件纳入版本控制
- **备份策略** - 定期备份配置文件

### 2. 部署策略

- **蓝绿部署** - 使用备份和回滚功能实现零停机部署
- **灰度发布** - 先在小范围测试新配置
- **监控告警** - 监控服务状态和性能指标
- **日志管理** - 定期清理和归档日志文件

### 3. 性能优化

- **索引优化** - 定期重建索引以保持性能
- **缓存策略** - 合理使用缓存减少重复计算
- **连接池** - 优化数据库连接池配置
- **资源监控** - 监控CPU、内存、磁盘使用情况

### 4. 安全配置

- **防火墙** - 配置防火墙规则限制访问
- **HTTPS** - 使用SSL/TLS加密通信
- **访问控制** - 实施API访问控制
- **日志审计** - 记录所有重要操作

## 故障排除

### 常见问题

1. **连接失败**
   - 检查SSH配置和网络连接
   - 验证用户名和密钥文件
   - 确认远程主机防火墙设置

2. **服务启动失败**
   - 检查配置文件格式
   - 验证依赖包安装
   - 查看错误日志

3. **分词服务不可用**
   - 检查远程分词服务状态
   - 验证网络连接
   - 检查配置中的URL和超时设置

4. **性能问题**
   - 监控系统资源使用情况
   - 优化索引配置
   - 调整批量处理大小

### 调试技巧

1. **详细日志** - 将日志级别设置为DEBUG
2. **手动测试** - 使用curl测试API端点
3. **配置验证** - 使用 `/config` 端点验证配置
4. **进程监控** - 使用 `htop` 或 `top` 监控进程

## 更新日志

### v1.0.0 (当前版本)

- ✅ FastAPI基础框架
- ✅ 配置文件系统
- ✅ 远程分词服务集成
- ✅ SSH部署脚本
- ✅ 系统服务管理
- ✅ 版本回滚功能
- ✅ 完整的API文档

## 支持

如有问题，请查看日志文件或联系技术支持。

---

**BeeSearch** - 让搜索变得简单高效