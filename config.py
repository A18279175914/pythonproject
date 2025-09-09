# -*- coding: utf-8 -*-
"""
WebSocket压测配置文件
"""

# WebSocket服务器配置
WEBSOCKET_URL = "wss://gametest.dartou.com:7599/ws"  # 请修改为你的实际WebSocket服务器地址

# 用户配置
USER_COUNT = 2000           # 总用户数
UID_START = 1000           # 起始UID
UID_END = 4000             # 结束UID
SPAWN_RATE = 100         # 每秒生成用户数

# 消息超时配置
MESSAGE_TIMEOUT = 5        # 消息响应超时时间（秒）

# 任务权重配置（数字越大执行频率越高） 
TASK_WEIGHTS = {
    'heartbeat': 0,       # 心跳包
    'get_server_time': 0,  # 获取服务器时间
    'create_role': 0,      # 创建角色
    'enter_game': 0,       # 进入游戏
    'get_home_info': 0,    # 获取大厅信息
    'get_items': 0,        # 获取道具信息
    'get_user_info': 0,    # 获取用户信息
}

# CommandType映射（来自dtcommon_cmd.proto，现在使用CMD_前缀）
COMMAND_TYPES = {
    'CMD_C2S_Login': 1,
    'CMD_S2C_Login': 2,
    'CMD_C2S_Logout': 3,
    'CMD_S2C_Logout': 4,
    'CMD_C2S_SysHeartBeat': 5,
    'CMD_S2C_SysHeartBeat': 6,
    'CMD_S2C_ForceQuit': 7,
    'CMD_C2S_ServerTime': 8,
    'CMD_S2C_ServerTime': 9,
    'CMD_C2S_CREATE_ROLE': 10001,
    'CMD_S2C_CREATE_ROLE': 10002,
    'CMD_C2S_ENTER_GAME': 10003,
    'CMD_S2C_ENTER_GAME': 10004,
    'CMD_C2S_HOME_INFO': 20001,
    'CMD_S2C_HOME_INFO': 20002,
    'CMD_C2S_ITEMS': 20003,
    'CMD_S2C_ITEMS': 20004,
    'CMD_C2S_USERINFO': 80000,
    'CMD_S2C_USERINFO': 80001,
}
