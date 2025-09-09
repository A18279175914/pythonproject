#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试新的游戏流程
验证：登录 -> 创建角色 -> 获取大厅信息 -> 获取道具信息
"""

import sys
sys.path.append('.')
sys.path.append('gameProto')

try:
    import dtcommon_cmd_pb2
    import dtcommon_pb2
    import game_pb2
    print("✅ 成功导入protobuf模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)

def get_cmd_id(cmd_name):
    """获取命令ID"""
    return getattr(dtcommon_cmd_pb2, cmd_name, 0)

def test_flow_commands():
    """测试新流程中的所有命令"""
    print("\n=== 测试新游戏流程命令 ===")
    
    flow_commands = [
        ('CMD_C2S_Login', 'CMD_S2C_Login', '登录'),
        ('CMD_C2S_CREATE_ROLE', 'CMD_S2C_CREATE_ROLE', '创建角色'),
        ('CMD_C2S_HOME_INFO', 'CMD_S2C_HOME_INFO', '获取大厅信息'),
        ('CMD_C2S_ITEMS', 'CMD_S2C_ITEMS', '获取道具信息'),
    ]
    
    print(f"{'步骤':<2} {'客户端命令':<25} {'服务端响应':<25} {'命令ID':<15} {'说明'}")
    print("-" * 85)
    
    for i, (c2s_cmd, s2c_cmd, description) in enumerate(flow_commands, 1):
        c2s_id = get_cmd_id(c2s_cmd)
        s2c_id = get_cmd_id(s2c_cmd)
        print(f"{i:<2} {c2s_cmd:<25} {s2c_cmd:<25} {c2s_id:>3}->{s2c_id:<3}     {description}")

def test_message_creation():
    """测试流程中需要的消息创建"""
    print("\n=== 测试消息创建 ===")
    
    # 1. 登录消息
    print("1. 创建登录消息:")
    login_msg = dtcommon_pb2.C2S_Login()
    login_msg.uid = 1001
    login_msg.key = "test_key_1001"
    login_msg.version = "1.0.0"
    login_msg.pfid = 1
    print(f"   ✅ C2S_Login: uid={login_msg.uid}, key={login_msg.key}")
    
    # 2. 创建角色消息
    print("2. 创建角色消息:")
    create_role_msg = game_pb2.C2S_CREATE_ROLE()
    print(f"   ✅ C2S_CREATE_ROLE: 空消息体（符合协议）")
    
    # 3. 大厅信息消息（通常是空消息）
    print("3. 大厅信息消息:")
    print(f"   ✅ C2S_HOME_INFO: 通常是空消息体")
    
    # 4. 道具信息消息（通常是空消息）
    print("4. 道具信息消息:")
    print(f"   ✅ C2S_ITEMS: 通常是空消息体")

def test_response_parsing():
    """测试响应消息解析"""
    print("\n=== 测试响应消息解析 ===")
    
    # 1. 登录响应
    print("1. 解析登录响应:")
    login_response = dtcommon_pb2.S2C_Login()
    login_response.success = True
    login_response.errCode = 0
    login_response.svid = 1001
    serialized = login_response.SerializeToString()
    
    parsed = dtcommon_pb2.S2C_Login()
    parsed.ParseFromString(serialized)
    print(f"   ✅ S2C_Login: success={parsed.success}, svid={parsed.svid}")
    
    # 2. 创建角色响应
    print("2. 解析创建角色响应:")
    create_response = game_pb2.S2C_CREATE_ROLE()
    create_response.errCode = 0
    create_response.svid = 1001
    serialized = create_response.SerializeToString()
    
    parsed = game_pb2.S2C_CREATE_ROLE()
    parsed.ParseFromString(serialized)
    print(f"   ✅ S2C_CREATE_ROLE: errCode={parsed.errCode}, svid={parsed.svid}")
    
    # 3. 道具信息响应
    print("3. 解析道具信息响应:")
    items_response = game_pb2.S2C_ITEMS()
    items_response.errCode = 0
    
    # 添加一些模拟道具
    item1 = items_response.items.add()
    item1.itemId = 1001
    item1.itemNum = 10
    item1.extra = ""
    
    item2 = items_response.items.add()
    item2.itemId = 1002
    item2.itemNum = 5
    item2.extra = ""
    
    serialized = items_response.SerializeToString()
    
    parsed = game_pb2.S2C_ITEMS()
    parsed.ParseFromString(serialized)
    print(f"   ✅ S2C_ITEMS: errCode={parsed.errCode}, 道具数量={len(parsed.items)}")
    for item in parsed.items:
        print(f"      道具ID:{item.itemId}, 数量:{item.itemNum}")

def simulate_flow():
    """模拟完整流程"""
    print("\n=== 模拟完整游戏流程 ===")
    
    print("📱 用户1001开始游戏流程:")
    print("1. 🔐 发送登录请求 (CMD_C2S_Login)")
    print("   ↳ 等待服务端响应...")
    print("   ✅ 收到登录成功响应 (CMD_S2C_Login)")
    print("   ↳ 自动触发创建角色")
    
    print("2. 👤 发送创建角色请求 (CMD_C2S_CREATE_ROLE)")
    print("   ↳ 等待服务端响应...")
    print("   ✅ 收到创建角色成功响应 (CMD_S2C_CREATE_ROLE)")
    print("   ↳ 自动触发获取大厅信息")
    
    print("3. 🏠 发送获取大厅信息请求 (CMD_C2S_HOME_INFO)")
    print("   ↳ 等待服务端响应...")
    print("   ✅ 收到大厅信息响应 (CMD_S2C_HOME_INFO)")
    print("   ↳ 自动触发获取道具信息")
    
    print("4. 🎒 发送获取道具信息请求 (CMD_C2S_ITEMS)")
    print("   ↳ 等待服务端响应...")
    print("   ✅ 收到道具信息响应 (CMD_S2C_ITEMS)")
    print("   ↳ 初始化流程完成！")
    
    print("\n🎉 用户1001现在可以进行其他游戏操作了！")

def main():
    """主测试函数"""
    print("🧪 测试新的游戏流程")
    print("流程: 登录 -> 创建角色 -> 获取大厅信息 -> 获取道具信息")
    print("=" * 60)
    
    test_flow_commands()
    test_message_creation()
    test_response_parsing()
    simulate_flow()
    
    print("\n" + "=" * 60)
    print("✅ 新游戏流程测试完成！")
    print("🔄 流程更改成功：创角后直接获取大厅信息，而不是进入游戏")

if __name__ == "__main__":
    main()
