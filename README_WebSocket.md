# WebSocket 压力测试使用说明

## 功能特性

- 支持1000个并发WebSocket连接
- UID范围：1000-2000
- 支持多种CommandType测试场景
- 基于protobuf协议通信
- 实时监控连接状态和响应时间

## 文件说明

- `ws_locustfile.py`: WebSocket压测主文件
- `config.py`: 配置文件，可修改服务器地址、用户数量等参数
- `dtcommon_pb2.py`: 自动生成的protobuf文件
- `dtcommon_cmd_pb2.py`: CommandType定义的protobuf文件

## 配置说明

在 `config.py` 中可以修改以下配置：

```python
# WebSocket服务器地址 - 请修改为你的实际服务器地址
WEBSOCKET_URL = "ws://localhost:9000/ws"

# 用户配置
USER_COUNT = 1000           # 总用户数
UID_START = 1000           # 起始UID
UID_END = 2000             # 结束UID
SPAWN_RATE = 10            # 每秒生成用户数

# 消息超时配置
MESSAGE_TIMEOUT = 5        # 消息响应超时时间（秒）
```

## 支持的CommandType测试场景

1. **登录流程**
   - C2S_Login (1): 用户登录
   - C2S_SysHeartBeat (5): 心跳包
   - C2S_ServerTime (8): 获取服务器时间

2. **游戏操作**
   - C2S_CREATE_ROLE (10001): 创建角色
   - C2S_ENTER_GAME (10003): 进入游戏
   - C2S_HOME_INFO (20001): 获取大厅信息
   - C2S_ITEMS (20003): 获取道具信息
   - C2S_USERINFO (80000): 获取用户信息

## 使用方法

### 1. 修改配置
首先在 `config.py` 中修改你的WebSocket服务器地址：
```python
WEBSOCKET_URL = "ws://your-server:port/ws"
```

### 2. 命令行方式运行
```bash
# 使用默认配置（1000用户，每秒生成10个）
locust -f ws_locustfile.py --users 1000 --spawn-rate 10

# 自定义参数
locust -f ws_locustfile.py --users 500 --spawn-rate 5 --run-time 300s
```

### 3. Web UI方式运行
```bash
# 启动Locust Web界面
locust -f ws_locustfile.py

# 然后打开浏览器访问 http://localhost:8089
# 在界面中设置：
# - Number of users: 1000
# - Spawn rate: 10
# - Host: (会自动使用配置文件中的地址)
```

## 测试数据说明

### 每个用户的游戏流程：
**初始化阶段（按顺序执行）：**
1. **建立WebSocket连接**
2. **用户登录** (C2S_Login)
3. **创建角色** (C2S_CREATE_ROLE)

**游戏循环阶段（按权重随机执行）：**
- **心跳包**: 权重10（最频繁，登录后执行）
- **获取服务器时间**: 权重5（登录后执行）
- **进入游戏**: 权重3（角色创建后执行）
- **获取大厅信息**: 权重2（角色创建后执行）
- **获取道具信息**: 权重2（角色创建后执行）
- **获取用户信息**: 权重1（角色创建后执行）

### 用户生命周期：
1. 建立WebSocket连接
2. **执行登录** (必须成功)
3. **创建角色** (必须成功)
4. 开始循环执行游戏操作
5. 断开连接时清理资源

## 监控指标

压测过程中可以监控以下指标：
- **RPS**: 每秒请求数
- **响应时间**: 平均、最小、最大响应时间
- **失败率**: 请求失败的百分比
- **并发连接数**: 同时保持的WebSocket连接数

## 注意事项

1. **服务器准备**: 确保你的WebSocket服务器能够处理1000个并发连接
2. **网络配置**: 检查防火墙和网络配置，确保能够访问目标服务器
3. **资源监控**: 监控客户端和服务器的CPU、内存使用情况
4. **协议兼容**: 确保服务器端支持的protobuf协议版本与客户端一致

## 故障排除

### 常见问题：

1. **连接失败**
   - 检查WebSocket服务器地址和端口
   - 确认服务器正在运行
   - 检查网络连通性

2. **protobuf错误**
   - 确保已正确生成protobuf文件
   - 检查协议版本兼容性

3. **性能问题**
   - 适当调整SPAWN_RATE避免瞬间大量连接
   - 监控系统资源使用情况
   - 考虑分布式测试

## 扩展功能

如需添加新的测试场景，可以：
1. 在 `config.py` 中添加新的CommandType
2. 在 `ws_locustfile.py` 中添加新的task方法
3. 调整task权重以控制执行频率
