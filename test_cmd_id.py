#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 get_cmd_id 方法的脚本
验证 protobuf 枚举命令的获取功能
"""

import sys
import os

# 添加项目路径
sys.path.append('.')
sys.path.append('gameProto')

try:
    import dtcommon_cmd_pb2
    print("✅ 成功导入 dtcommon_cmd_pb2")
except ImportError as e:
    print(f"❌ 无法导入 dtcommon_cmd_pb2: {e}")
    sys.exit(1)

class TestCmdIdGetter:
    """测试命令ID获取器"""
    
    def get_cmd_id(self, cmd_name):
        """获取命令ID，直接使用protobuf枚举"""
        return getattr(dtcommon_cmd_pb2, cmd_name, 0)
    
    def test_basic_commands(self):
        """测试基础命令"""
        print("\n=== 测试基础命令 ===")
        basic_commands = [
            'CMD_C2S_Login',
            'CMD_S2C_Login',
            'CMD_C2S_Logout',
            'CMD_S2C_Logout',
            'CMD_C2S_SysHeartBeat',
            'CMD_S2C_SysHeartBeat',
            'CMD_C2S_ServerTime',
            'CMD_S2C_ServerTime'
        ]
        
        for cmd in basic_commands:
            cmd_id = self.get_cmd_id(cmd)
            status = '✅' if cmd_id > 0 else '❌'
            print(f"{status} {cmd:<25} = {cmd_id}")
    
    def test_game_flow_commands(self):
        """测试游戏流程命令"""
        print("\n=== 测试游戏流程命令 ===")
        game_commands = [
            'CMD_C2S_CREATE_ROLE',
            'CMD_S2C_CREATE_ROLE',
            'CMD_C2S_ENTER_GAME',
            'CMD_S2C_ENTER_GAME',
            'CMD_C2S_HOME_INFO',
            'CMD_S2C_HOME_INFO',
            'CMD_C2S_ITEMS',
            'CMD_S2C_ITEMS',
            'CMD_C2S_USERINFO',
            'CMD_S2C_USERINFO'
        ]
        
        for cmd in game_commands:
            cmd_id = self.get_cmd_id(cmd)
            status = '✅' if cmd_id > 0 else '❌'
            print(f"{status} {cmd:<25} = {cmd_id}")
    
    def test_advanced_commands(self):
        """测试高级功能命令"""
        print("\n=== 测试高级功能命令 ===")
        advanced_commands = [
            'CMD_C2S_HERO_LIST',
            'CMD_S2C_HERO_LIST',
            'CMD_C2S_ARENA_INFO',
            'CMD_S2C_ARENA_INFO',
            'CMD_C2S_BARRACK_TRAIN',
            'CMD_S2C_BARRACK_TRAIN',
            'CMD_C2S_TECHTREE_LIST',
            'CMD_S2C_TECHTREE_LIST',
            'CMD_C2S_LEAGUE_ADVOCATE',
            'CMD_C2S_SHOP_ITEM_LIST'
        ]
        
        for cmd in advanced_commands:
            cmd_id = self.get_cmd_id(cmd)
            status = '✅' if cmd_id > 0 else '❌'
            print(f"{status} {cmd:<25} = {cmd_id}")
    
    def test_nonexistent_commands(self):
        """测试不存在的命令"""
        print("\n=== 测试不存在的命令 ===")
        fake_commands = [
            'CMD_NONEXISTENT',
            'CMD_C2S_FAKE_COMMAND',
            'INVALID_COMMAND',
            'CMD_TEST_123'
        ]
        
        for cmd in fake_commands:
            cmd_id = self.get_cmd_id(cmd)
            status = '⚠️' if cmd_id == 0 else '❌'
            print(f"{status} {cmd:<25} = {cmd_id} (应该返回0)")
    
    def test_all_available_commands(self):
        """测试所有可用命令的数量和范围"""
        print("\n=== 统计所有可用命令 ===")
        
        # 获取所有CMD_开头的属性
        all_commands = [attr for attr in dir(dtcommon_cmd_pb2) if attr.startswith('CMD_')]
        
        print(f"总命令数量: {len(all_commands)}")
        
        # 统计不同类型的命令
        c2s_count = len([cmd for cmd in all_commands if 'C2S' in cmd])
        s2c_count = len([cmd for cmd in all_commands if 'S2C' in cmd])
        other_count = len(all_commands) - c2s_count - s2c_count
        
        print(f"C2S命令数量: {c2s_count}")
        print(f"S2C命令数量: {s2c_count}")
        print(f"其他命令数量: {other_count}")
        
        # 显示命令ID范围
        cmd_ids = [self.get_cmd_id(cmd) for cmd in all_commands]
        min_id = min(cmd_ids)
        max_id = max(cmd_ids)
        
        print(f"命令ID范围: {min_id} - {max_id}")
        
        # 显示前10个和后10个命令作为示例
        print("\n前10个命令:")
        for cmd in sorted(all_commands)[:10]:
            cmd_id = self.get_cmd_id(cmd)
            print(f"  {cmd:<30} = {cmd_id}")
        
        print("\n后10个命令:")
        for cmd in sorted(all_commands)[-10:]:
            cmd_id = self.get_cmd_id(cmd)
            print(f"  {cmd:<30} = {cmd_id}")
    
    def test_performance(self):
        """测试性能"""
        print("\n=== 性能测试 ===")
        import time
        
        test_cmd = 'CMD_C2S_Login'
        iterations = 100000
        
        start_time = time.time()
        for _ in range(iterations):
            cmd_id = self.get_cmd_id(test_cmd)
        end_time = time.time()
        
        total_time = end_time - start_time
        avg_time = (total_time / iterations) * 1000000  # 微秒
        
        print(f"执行 {iterations:,} 次 get_cmd_id 调用")
        print(f"总耗时: {total_time:.4f} 秒")
        print(f"平均耗时: {avg_time:.2f} 微秒/次")
        print(f"每秒可执行: {iterations/total_time:,.0f} 次")
    
    def run_all_tests(self):
        """运行所有测试"""
        print("🧪 开始测试 get_cmd_id 方法")
        print("=" * 50)
        
        self.test_basic_commands()
        self.test_game_flow_commands()
        self.test_advanced_commands()
        self.test_nonexistent_commands()
        self.test_all_available_commands()
        self.test_performance()
        
        print("\n" + "=" * 50)
        print("🎉 所有测试完成！")

def main():
    """主函数"""
    tester = TestCmdIdGetter()
    tester.run_all_tests()

if __name__ == "__main__":
    main()
