# BeeSearch项目总结

## 项目概述
BeeSearch是一个基于FastAPI + Whoosh的轻量级全文搜索引擎，支持中文分词和远程分词服务。

## 技术架构
- **后端**: FastAPI + SQLAlchemy + SQLite + Whoosh
- **前端**: Vue3 + Element Plus
- **分词**: 支持jieba本地分词和远程分词服务
- **部署**: 支持Docker容器化和系统服务部署

## 核心功能
1. **文档管理**: 支持单篇文档添加、批量添加、更新和删除
2. **全文搜索**: 支持中文关键词搜索、多字段搜索、高亮显示
3. **分词服务**: 集成jieba分词，支持远程分词服务调用
4. **API接口**: RESTful API设计，支持Swagger文档
5. **SDK支持**: 提供Python同步客户端SDK，简化调用

## 项目结构
```
beeSearch/
├── app/                    # 核心应用代码
│   ├── api/               # API路由
│   ├── core/              # 核心配置
│   ├── models/            # 数据模型
│   ├── services/          # 业务逻辑
│   └── utils/             # 工具函数
├── client/                # Python SDK
│   ├── bee_search_sdk.py  # 同步客户端
│   ├── example_simple.py  # 使用示例
│   └── README.md          # SDK文档
├── deploy.sh              # 远程部署脚本
├── deploy_local.sh        # 本地部署脚本
├── main.py               # 应用入口
└── requirements.txt      # 依赖列表
```

## 部署方案
- **远程部署**: `./deploy.sh deploy -h 118.25.178.235 -u lighthouse -d /home/lighthouse/beeSearch`
- **本地部署**: `./deploy_local.sh <command>`
- **状态检查**: `./deploy.sh status -h 118.25.178.235 -u lighthouse -d /home/lighthouse/beeSearch`
- **预设配置**: `./deploy.sh status @lighthouse` - 使用预设配置快速操作

## SDK使用
```python
from bee_search_sdk import BeeSearchClient

# 创建客户端
client = BeeSearchClient(base_url="http://localhost:8201")

# 添加文档
client.add_document("doc1", "北京旅游", "北京是中国的首都")

# 搜索文档
results = client.search("北京")
```

## 关键优化
1. **统一日志系统**: 所有模块使用结构化日志
2. **代码结构优化**: 模块化设计，职责分离
3. **错误处理**: 完善的异常捕获和处理机制
4. **远程分词**: 支持远程分词服务调用
5. **SDK封装**: 提供简洁的同步客户端
6. **预设配置**: 支持@lighthouse和@local快速部署配置

## 服务状态
- ✅ 服务运行正常
- ✅ 中文搜索功能正常
- ✅ SDK测试通过
- ✅ 部署脚本验证完成
- ✅ 本地和远程部署方案就绪
- ✅ 预设配置功能修复完成
- **本地服务**: 运行中 (http://localhost:8201)
- **远程服务**: 已部署 (http://118.25.178.235:8201) - 云服务器安全组限制外部访问
- **部署状态**: ✅ 成功完成远程部署

## 踩坑记录
- **bash关联数组兼容性**: macOS默认bash版本不支持关联数组，改用普通数组+管道分隔符方案
- **参数解析逻辑**: 修复了预设配置参数解析的索引问题，从位置参数改为数组处理
- **SSH端口配置**: 确保SSH端口正确配置，非22端口自动添加-p参数
- **配置文件冲突问题**: 发现beeSearch.service与config.json的端口配置冲突，通过环境变量机制解决，确保config.json配置优先

## 端口配置

- 服务端口: 8201
- API文档: http://localhost:8201/docs
- 健康检查: http://localhost:8201/health

## 配置冲突解决方案

**问题**: beeSearch.service通过Environment=PORT=8201设置端口，而应用默认从config.json读取端口配置，存在配置冲突风险。

**解决方案**: 
1. 修改main.py，支持从环境变量读取PORT配置，优先级高于config.json
2. 在beeSearch.service中添加Environment=PORT=8201，确保服务使用正确端口
3. 保留config.json中的端口配置作为默认值，确保本地运行正常

**实现效果**: 
- 环境变量PORT > config.json端口配置 > 默认端口8000
- systemd服务启动时使用环境变量端口8201
- 本地开发使用config.json配置的8201端口
- 完全消除配置冲突，确保config.json配置优先原则