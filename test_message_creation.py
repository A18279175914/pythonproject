#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试protobuf消息创建和序列化
验证修复后的消息体创建功能
"""

import sys
sys.path.append('.')
sys.path.append('gameProto')

try:
    import dtcommon_pb2
    import game_pb2
    print("✅ 成功导入protobuf模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)

def test_login_message():
    """测试登录消息创建"""
    print("\n=== 测试登录消息 ===")
    
    login_msg = dtcommon_pb2.C2S_Login()
    login_msg.uid = 1001
    login_msg.key = "test_key_1001"
    login_msg.version = "1.0.0"
    login_msg.pfid = 1
    
    serialized = login_msg.SerializeToString()
    print(f"✅ C2S_Login 消息创建成功")
    print(f"   uid: {login_msg.uid}")
    print(f"   key: {login_msg.key}")
    print(f"   version: {login_msg.version}")
    print(f"   pfid: {login_msg.pfid}")
    print(f"   序列化长度: {len(serialized)} 字节")
    
    return login_msg

def test_create_role_message():
    """测试创建角色消息创建"""
    print("\n=== 测试创建角色消息 ===")
    
    create_role_msg = game_pb2.C2S_CREATE_ROLE()
    serialized = create_role_msg.SerializeToString()
    
    print(f"✅ C2S_CREATE_ROLE 消息创建成功")
    print(f"   消息体为空（符合proto定义）")
    print(f"   序列化长度: {len(serialized)} 字节")
    
    return create_role_msg

def test_enter_game_message():
    """测试进入游戏消息创建"""
    print("\n=== 测试进入游戏消息 ===")
    
    enter_game_msg = game_pb2.C2S_ENTER_GAME()
    enter_game_msg.svid = 1001  # 区服ID
    
    serialized = enter_game_msg.SerializeToString()
    print(f"✅ C2S_ENTER_GAME 消息创建成功")
    print(f"   svid: {enter_game_msg.svid}")
    print(f"   序列化长度: {len(serialized)} 字节")
    
    return enter_game_msg

def test_heartbeat_message():
    """测试心跳消息创建"""
    print("\n=== 测试心跳消息 ===")
    
    heartbeat_msg = dtcommon_pb2.C2S_SysHeartBeat()
    serialized = heartbeat_msg.SerializeToString()
    
    print(f"✅ C2S_SysHeartBeat 消息创建成功")
    print(f"   消息体为空（符合proto定义）")
    print(f"   序列化长度: {len(serialized)} 字节")
    
    return heartbeat_msg

def test_server_time_message():
    """测试获取服务器时间消息创建"""
    print("\n=== 测试服务器时间消息 ===")
    
    time_msg = dtcommon_pb2.C2S_ServerTime()
    serialized = time_msg.SerializeToString()
    
    print(f"✅ C2S_ServerTime 消息创建成功")
    print(f"   消息体为空（符合proto定义）")
    print(f"   序列化长度: {len(serialized)} 字节")
    
    return time_msg

def test_packet_creation():
    """测试完整Packet创建"""
    print("\n=== 测试完整Packet创建 ===")
    
    # 创建登录消息
    login_msg = dtcommon_pb2.C2S_Login()
    login_msg.uid = 1001
    login_msg.key = "test_key_1001"
    login_msg.version = "1.0.0"
    login_msg.pfid = 1
    
    # 创建Packet
    packet = dtcommon_pb2.Packet()
    packet.cmd = 1  # CMD_C2S_Login
    packet.body = login_msg.SerializeToString()
    
    # 序列化整个包
    serialized_packet = packet.SerializeToString()
    
    print(f"✅ 完整Packet创建成功")
    print(f"   cmd: {packet.cmd}")
    print(f"   body长度: {len(packet.body)} 字节")
    print(f"   完整包长度: {len(serialized_packet)} 字节")
    
    # 模拟添加包长度前缀
    import struct
    packet_length = len(serialized_packet)
    final_message = struct.pack('<H', packet_length) + serialized_packet
    
    print(f"   添加长度前缀后: {len(final_message)} 字节")
    print(f"   前缀内容: {list(final_message[:2])}")
    
    return final_message

def test_response_parsing():
    """测试响应消息解析"""
    print("\n=== 测试响应消息解析 ===")
    
    # 模拟创建一个登录响应
    login_response = dtcommon_pb2.S2C_Login()
    login_response.success = True
    login_response.errCode = 0  # 假设0表示成功
    login_response.errMsg = ""
    login_response.svid = 1001
    
    # 序列化
    serialized = login_response.SerializeToString()
    
    print(f"✅ 创建S2C_Login响应")
    print(f"   success: {login_response.success}")
    print(f"   errCode: {login_response.errCode}")
    print(f"   svid: {login_response.svid}")
    
    # 测试解析
    parsed_response = dtcommon_pb2.S2C_Login()
    parsed_response.ParseFromString(serialized)
    
    print(f"✅ 解析响应成功")
    print(f"   解析后success: {parsed_response.success}")
    print(f"   解析后svid: {parsed_response.svid}")
    
    return parsed_response

def main():
    """主测试函数"""
    print("🧪 测试protobuf消息创建和序列化")
    print("=" * 50)
    
    try:
        test_login_message()
        test_create_role_message()
        test_enter_game_message()
        test_heartbeat_message()
        test_server_time_message()
        test_packet_creation()
        test_response_parsing()
        
        print("\n" + "=" * 50)
        print("🎉 所有消息创建测试通过！")
        print("✅ 修复后的消息体创建功能正常工作")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
