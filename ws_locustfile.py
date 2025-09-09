# -*- coding: utf-8 -*-
import json
import struct
import time
import random
import ssl
from locust import User, task, events
from locust.exception import LocustError
import websocket
import threading
import socket

# 导入配置文件
from config import (
    WEBSOCKET_URL, USER_COUNT, UID_START, UID_END, SPAWN_RATE,
    MESSAGE_TIMEOUT, TASK_WEIGHTS
)

# 导入生成的protobuf文件
try:
    import sys
    sys.path.append('gameProto')
    # 使用相对导入避免符号冲突
    from gameProto import dtcommon_cmd_pb2
    from gameProto import dtcommon_pb2
    from gameProto import game_pb2
    from gameProto import build_pb2
    from gameProto import gm_pb2
    from gameProto import battle_pb2
    print("成功导入protobuf文件")
    print("已解决符号冲突，CommandType使用CMD_前缀")
except ImportError as e:
    print(f"警告: 无法导入protobuf文件，将使用模拟数据: {e}")
    dtcommon_cmd_pb2 = None
    dtcommon_pb2 = None
    game_pb2 = None
    build_pb2 = None
    gm_pb2 = None
    battle_pb2 = None

class WebSocketUser(User):
    """WebSocket用户基类"""
    abstract = True  # 这是一个基类，不会直接实例化
    tasks = []  # 空任务列表，因为我们在on_start中执行所有操作
    
    # 类级别的用户ID计数器，用于依次分配UID
    _uid_counter = UID_START
    _uid_lock = threading.Lock()  # 线程锁，确保UID分配的线程安全
    
    def __init__(self, environment):
        super().__init__(environment)
        self.ws = None
        self.uid = None
        self.connected = False
        self.message_count = 0
        self.message_buffer = b''  # 消息缓冲区
        self.heartbeat_thread = None
        self.stop_heartbeat = False
    
    @classmethod
    def get_next_uid(cls):
        """依次获取下一个用户ID，线程安全"""
        with cls._uid_lock:
            if cls._uid_counter > UID_END:
                # 如果超出范围，返回None表示无法分配更多UID
                return None
            
            current_uid = cls._uid_counter
            cls._uid_counter += 1
            return current_uid
    
    def get_cmd_id(self, cmd_name):
        """获取命令ID，直接使用protobuf枚举"""
        try:
            cmd_id = dtcommon_cmd_pb2.CommandType.Value(cmd_name)
            # print(f"获取命令ID: {cmd_name} -> {cmd_id}")
            return cmd_id
        except ValueError as e:
            print(f"警告: 命令ID {cmd_name} 未找到，使用默认值0")
            return 0
        
    def connect(self):
        """建立WebSocket连接"""
        try:
            # 使用websocket-client的WebSocketApp，支持更好的消息处理
            self.message_buffer = b''  # 初始化消息缓冲区
            print(f"WebSocket连接地址: {WEBSOCKET_URL}")
            # 设置WebSocket选项，禁用SSL证书验证
            websocket.enableTrace(True)
            self.ws = websocket.WebSocketApp(
                WEBSOCKET_URL,
                on_open=self._on_open,
                on_message=self._on_message,
                on_error=self._on_error,
                on_close=self._on_close
            )
            
            # 启动WebSocket连接（在单独线程中）
            self.ws_thread = threading.Thread(
                target=lambda: self.ws.run_forever(sslopt={"cert_reqs": ssl.CERT_NONE})  # 在这里设置SSL选项
            )
            self.ws_thread.daemon = True
            self.ws_thread.start()
            
            # 等待连接建立
            timeout = 5
            for _ in range(timeout * 10):
                if self.connected:
                    break
                time.sleep(0.1)
            
            if self.connected:
                print(f"WebSocket连接已建立，用户ID: {self.uid}")
                return True
            else:
                print(f"WebSocket连接超时，用户ID: {self.uid}")
                return False
            
        except Exception as e:
            print(f"WebSocket连接失败: {e}")
            self.connected = False
            return False
    
    def _on_open(self, ws):
        """WebSocket连接打开回调"""
        self.connected = True
        print(f"用户 {self.uid} WebSocket连接已打开")
        # 启动心跳线程
        self._start_heartbeat()
    
    def _on_message(self, ws, message):
        """WebSocket消息接收回调，支持消息缓冲"""
        try:
            # 将新数据添加到缓冲区
            # 处理缓冲区中的所有完整消息
            self._process_buffer(message)
            
        except Exception as e:
            print(f"用户 {self.uid} 处理接收消息失败: {e}")
    
    def _on_error(self, ws, error):
        """WebSocket错误回调"""
        print(f"用户 {self.uid} WebSocket错误: {error}")
        self.connected = False
        self._stop_heartbeat()
    
    def _on_close(self, ws, close_status_code, close_msg):
        """WebSocket连接关闭回调"""
        print(f"用户 {self.uid} WebSocket连接已关闭: {close_status_code} - {close_msg}")
        self.connected = False
        self._stop_heartbeat()
    
    def _start_heartbeat(self):
        """启动心跳线程"""
        if self.heartbeat_thread is None or not self.heartbeat_thread.is_alive():
            self.stop_heartbeat = False
            self.heartbeat_thread = threading.Thread(target=self._heartbeat_worker)
            self.heartbeat_thread.daemon = True
            self.heartbeat_thread.start()
            print(f"用户 {self.uid} 心跳线程已启动")
    
    def _stop_heartbeat(self):
        """停止心跳线程"""
        self.stop_heartbeat = True
        if self.heartbeat_thread and self.heartbeat_thread.is_alive():
            self.heartbeat_thread.join(timeout=2)
            if self.heartbeat_thread.is_alive():
                print(f"用户 {self.uid} 心跳线程未能正常结束")
        print(f"用户 {self.uid} 心跳线程已停止")
    
    def _heartbeat_worker(self):
        """心跳工作线程，每5秒发送一次心跳"""
        while not self.stop_heartbeat and self.connected:
            try:
                if self.connected and self.ws:
                    # 发送心跳命令
                    self.send_protobuf_message(self.get_cmd_id('CMD_C2S_SysHeartBeat'))
                    print(f"用户 {self.uid} 发送心跳")
                
                # 等待5秒，但每0.1秒检查一次是否需要停止
                for _ in range(50):  # 5秒 = 50 * 0.1秒
                    if self.stop_heartbeat or not self.connected:
                        break
                    time.sleep(0.1)
                        
            except Exception as e:
                print(f"用户 {self.uid} 心跳发送失败: {e}")
                break
        
        print(f"用户 {self.uid} 心跳工作线程已退出")
    
    def _process_buffer(self, message_data):
        """处理接收到的消息，直接使用Packet协议解析"""
        try:
            if not message_data:
                return b''
                
            # 直接解析消息
            parsed_message = self._parse_message(message_data)
            if parsed_message:
                # 处理解析后的消息
                self._handle_received_message(parsed_message)
                self.message_count += 1
        except Exception as e:
            print(f"用户 {self.uid} 处理消息失败: {e}")
        
        return b''  # 不需要缓冲区了
    
    def _parse_message(self, raw_data):
        """解析接收到的消息，按照dtcommon.proto中的Packet结构"""
        try:
            if dtcommon_pb2:
                # 直接使用protobuf解析
                packet = dtcommon_pb2.Packet()
                packet.ParseFromString(raw_data)
                return packet
            else:
                # 模拟解析（用于测试）
                return None
                
        except Exception as e:
            print(f"用户 {self.uid} 解析消息失败: {e}")
            return None
    
    def _handle_received_message(self, packet):
        """处理接收到的服务端消息"""
        if not packet:
            return
            
        cmd = packet.cmd
        body = packet.body
        print(f"用户 {self.uid} 收到消息: {cmd}")
        # 根据不同的CMD类型进行处理
        if cmd == self.get_cmd_id('CMD_S2C_Login'):
            # 处理登录响应
            self._handle_login_response(body)
        elif cmd == self.get_cmd_id('CMD_S2C_CREATE_ROLE'):
            # 处理创建角色响应
            self._handle_create_role_response(body)
        elif cmd == self.get_cmd_id('CMD_S2C_HOME_INFO'):
            # 处理大厅信息响应
            self._handle_home_info_response(body)
        elif cmd == self.get_cmd_id('CMD_S2C_LV_UP'):
            # 处理建筑升级响应
            self._handle_lv_up_response(body)
        elif cmd == self.get_cmd_id('CMD_S2C_LV_UP_SUCCESS'):
            # 处理建筑升级成功推送
            self._handle_lv_up_success(body)
        elif cmd == self.get_cmd_id('CMD_S2C_CRUSADE_RES'):
            # 处理GM讨伐结算响应
            self._handle_crusade_res_response(body)
        elif cmd == self.get_cmd_id('CMD_S2C_ITEMS'):
            # 处理道具信息响应
            self._handle_items_response(body)
        elif cmd == self.get_cmd_id('CMD_S2C_ENTER_GAME'):
            # 处理进入游戏响应
            self._handle_enter_game_response(body)
        elif cmd == self.get_cmd_id('CMD_S2C_BATTLE_INFO'):
            # 处理战斗信息响应
            self._handle_battle_info_response(body)
        elif cmd == self.get_cmd_id('CMD_S2C_SysHeartBeat'):
            # 处理心跳响应
            # print(f"用户 {self.uid} 收到心跳响应")
            pass
        else:
            # 处理其他消息
            print(f"用户 {self.uid} 收到未知消息 CMD_{cmd}")
        
        # 记录接收到的消息统计
        events.request.fire(
            request_type="WebSocket_Receive",
            name=f"RECV_CMD_{cmd}",
            response_time=0,  # 接收消息不需要响应时间
            response_length=len(body) if body else 0,  # 添加响应长度
            exception=None,
            context={}
        )
    
    def _handle_login_response(self, body):
        """处理登录响应，登录成功后自动创建角色"""
        try:
            if dtcommon_pb2 and body:
                # 解析登录响应
                login_response = dtcommon_pb2.S2C_Login()
                login_response.ParseFromString(body)
                print(f"用户 {self.uid} 登录响应: {login_response}")
                if login_response.errCode == 200:
                    print(f"用户 {self.uid} 登录成功")
                    self.is_logged_in = True
                    
                    # 等待一下模拟网络延迟
                    time.sleep(0.1)
                    
                    # 自动发送创建角色命令
                    try:
                        if game_pb2:
                            enter_game_msg = game_pb2.C2S_ENTER_GAME()
                            enter_game_msg.svid = 1
                            self.send_protobuf_message(self.get_cmd_id('CMD_C2S_ENTER_GAME'), enter_game_msg)
                        else:
                            self.send_protobuf_message(self.get_cmd_id('CMD_C2S_ENTER_GAME'))
                        print(f"用户 {self.uid} 自动发送进入游戏命令")
                    except Exception as e:
                        print(f"用户 {self.uid} 发送进入游戏命令失败: {e}")
                else:
                    print(f"用户 {self.uid} 登录失败: {login_response.errMsg}")
            else:
                # 模拟模式，假设登录成功
                print(f"用户 {self.uid} 登录成功（模拟）")
                self.is_logged_in = True
                time.sleep(0.1)
                if game_pb2:
                    enter_game_msg = game_pb2.C2S_ENTER_GAME()
                    self.send_protobuf_message(self.get_cmd_id('CMD_C2S_ENTER_GAME'), enter_game_msg)
                else:
                    self.send_protobuf_message(self.get_cmd_id('CMD_C2S_ENTER_GAME'))
                
        except Exception as e:
            print(f"用户 {self.uid} 处理登录响应失败: {e}")
    
    def _handle_create_role_response(self, body):
        """处理创建角色响应，成功后自动进入游戏"""
        try:
            if game_pb2 and body:
                # 解析创建角色响应
                create_role_response = game_pb2.S2C_CREATE_ROLE()
                create_role_response.ParseFromString(body)
                
                # 检查错误码（假设ErrorCode.INVALID_CODE = 0 表示成功）
                if create_role_response.errCode == 200:  # ErrorCode.Default = 200 才是成功
                    print(f"用户 {self.uid} 创建角色成功")
                    self.is_role_created = True
                    
                    # 等待一下模拟网络延迟
                    time.sleep(0.1)
                    
                    # 自动发送获取大厅信息命令
                    try:
                        # 创建大厅信息请求消息
                        if build_pb2:
                            home_info_msg = build_pb2.C2S_HOME_INFO()
                            self.send_protobuf_message(self.get_cmd_id('CMD_C2S_HOME_INFO'), home_info_msg)
                        else:
                            self.send_protobuf_message(self.get_cmd_id('CMD_C2S_HOME_INFO'))
                        print(f"用户 {self.uid} 自动发送获取大厅信息命令")
                    except Exception as e:
                        print(f"用户 {self.uid} 发送获取大厅信息命令失败: {e}")
                else:
                    print(f"用户 {self.uid} 创建角色失败，错误码: {create_role_response.errCode}")
            else:
                # 模拟模式，假设创建角色成功
                print(f"用户 {self.uid} 创建角色成功（模拟）")
                self.is_role_created = True
                time.sleep(0.1)
                if build_pb2:
                    home_info_msg = build_pb2.C2S_HOME_INFO()
                    self.send_protobuf_message(self.get_cmd_id('CMD_C2S_HOME_INFO'), home_info_msg)
                else:
                    self.send_protobuf_message(self.get_cmd_id('CMD_C2S_HOME_INFO'))
                
        except Exception as e:
            print(f"用户 {self.uid} 处理创建角色响应失败: {e}")
    
    def _handle_home_info_response(self, body):
        """处理大厅信息响应，成功后可以进行其他操作"""
        try:
            print(f"用户 {self.uid} 收到大厅信息响应")
            
            # 解析大厅信息响应
            if build_pb2 and body:
                home_info_response = build_pb2.S2C_HOME_INFO()
                home_info_response.ParseFromString(body)
                
                if home_info_response.errCode == 200:  # ErrorCode.Default = 200 才是成功
                    print(f"用户 {self.uid} 获取大厅信息成功，木材:{home_info_response.wood}，食物:{home_info_response.food}")
                    
                    # 等待一下再发送下一个请求
            
                    time.sleep(1)
                    # try:
                    #     # 发送建筑升级命令
                    #     if build_pb2:
                            

                    #         lv_up_msg = build_pb2.C2S_LV_UP()
                    #         lv_up_msg.type = 1  # 1 是建筑
                    #         lv_up_msg.id = 1    # 建筑id
                    #         self.send_protobuf_message(self.get_cmd_id('CMD_C2S_LV_UP'), lv_up_msg)
                    #     else:
                    #         self.send_protobuf_message(self.get_cmd_id('CMD_C2S_LV_UP'))
                    #     print(f"用户 {self.uid} 自动发送建筑升级命令 (type=1, id=2)")
                    # except Exception as e:
                    #     print(f"用户 {self.uid} 发送建筑升级命令失败: {e}")
                    # time.sleep(1)
                    # 发送战斗信息请求
                    try:
                        if battle_pb2:
                            battle_info_msg = battle_pb2.C2S_BATTLE_INFO()
                            self.send_protobuf_message(self.get_cmd_id('CMD_C2S_BATTLE_INFO'), battle_info_msg)
                            print(f"用户 {self.uid} 发送获取战斗信息命令")
                    except Exception as e:
                        print(f"用户 {self.uid} 发送获取战斗信息命令失败: {e}")
                else:
                    print(f"用户 {self.uid} 获取大厅信息失败，错误码: {home_info_response.errCode}")
            else:
                # 模拟模式
                print(f"用户 {self.uid} 获取大厅信息成功（模拟）")
                time.sleep(1)
                if build_pb2:
                    lv_up_msg = build_pb2.C2S_LV_UP()
                    lv_up_msg.type = 1  # 1 是建筑
                    lv_up_msg.id = 2    # 建筑id
                    self.send_protobuf_message(self.get_cmd_id('CMD_C2S_LV_UP'), lv_up_msg)
                else:
                    self.send_protobuf_message(self.get_cmd_id('CMD_C2S_LV_UP'))
                print(f"用户 {self.uid} 自动发送建筑升级命令 (type=1, id=2)（模拟）")
                
        except Exception as e:
            print(f"用户 {self.uid} 处理大厅信息响应失败: {e}")
    
    def _handle_lv_up_response(self, body):
        """处理建筑升级响应，成功后可以进行其他操作"""
        try:
            print(f"用户 {self.uid} 收到建筑升级响应")
            
            # 解析建筑升级响应
            if build_pb2 and body:
                lv_up_response = build_pb2.S2C_LV_UP()
                lv_up_response.ParseFromString(body)
                
                if lv_up_response.errCode == 200:  # ErrorCode.Default = 200 才是成功
                    print(f"用户 {self.uid} 建筑升级请求成功，建筑ID:{lv_up_response.id}，开始时间:{lv_up_response.startTime}，结束时间:{lv_up_response.endTime}")
                    print(f"用户 {self.uid} 等待服务端推送升级完成消息...")
                     
                else:
                    print(f"用户 {self.uid} 建筑升级请求失败，错误码: {lv_up_response.errCode}")
            else:
                # 模拟模式
                print(f"用户 {self.uid} 建筑升级成功（模拟）")
                time.sleep(1)
                self.send_protobuf_message(self.get_cmd_id('CMD_C2S_ITEMS'))
                print(f"用户 {self.uid} 自动发送获取道具信息命令（模拟）")
                
        except Exception as e:
            print(f"用户 {self.uid} 处理建筑升级响应失败: {e}")
    
    def _handle_lv_up_success(self, body):
        """处理建筑升级成功推送，检查等级并决定是否继续升级"""
        try:
            print(f"用户 {self.uid} 收到建筑升级成功推送")
            
            # 解析建筑升级成功推送
            if build_pb2 and body:
                lv_up_success = build_pb2.S2C_LV_UP_SUCCESS()
                lv_up_success.ParseFromString(body)
                
                if lv_up_success.errCode == 200:  # ErrorCode.Default = 200 才是成功
                    current_level = lv_up_success.lv
                    building_id = lv_up_success.id
                    building_type = lv_up_success.type
                    
                    print(f"用户 {self.uid} 建筑升级完成！建筑ID:{building_id}, 类型:{building_type}, 当前等级:{current_level}")
                    
                    # 检查是否需要继续升级
                    if current_level < 15:
                        print(f"用户 {self.uid} 当前等级{current_level}，继续升级到15级...")
                        time.sleep(1)
                        try:
                            # 继续发送升级命令，使用从推送消息中获取的参数
                            lv_up_msg = build_pb2.C2S_LV_UP()
                            lv_up_msg.type = building_type  # 使用推送消息中的类型
                            lv_up_msg.id = building_id      # 使用推送消息中的建筑ID
                            self.send_protobuf_message(self.get_cmd_id('CMD_C2S_LV_UP'), lv_up_msg)
                            print(f"用户 {self.uid} 发送下一次升级命令 (type={building_type}, id={building_id})")
                        except Exception as e:
                            print(f"用户 {self.uid} 发送升级命令失败: {e}")
                    else:
                        print(f"用户 {self.uid} 建筑已达到15级，升级完成！开始调用GM接口...")
                        time.sleep(1)
                        try:
                            # 调用GM接口进行讨伐结算
                            success = self.call_gm_crusade_res(is_win=1, chapter_id=1, level_id=1)
                            if success:
                                print(f"用户 {self.uid} GM接口调用成功")
                            else:
                                print(f"用户 {self.uid} GM接口调用失败")
                        except Exception as e:
                            print(f"用户 {self.uid} GM接口调用异常: {e}")
                else:
                    print(f"用户 {self.uid} 建筑升级成功推送错误码异常: {lv_up_success.errCode}")
            else:
                # 模拟模式
                print(f"用户 {self.uid} 建筑升级成功推送（模拟），假设达到15级")
                time.sleep(1)
                # 调用GM接口进行讨伐结算
                success = self.call_gm_crusade_res(is_win=1, chapter_id=1, level_id=1)
                if success:
                    print(f"用户 {self.uid} GM接口调用成功（模拟）")
                else:
                    print(f"用户 {self.uid} GM接口调用失败（模拟）")
                
        except Exception as e:
            print(f"用户 {self.uid} 处理建筑升级成功推送失败: {e}")
    
    def _handle_crusade_res_response(self, body):
        """处理GM讨伐结算响应，成功后继续推送下一关卡GM消息"""
        try:
            print(f"用户 {self.uid} 收到GM讨伐结算响应")
            
            # 解析讨伐结算响应
            if battle_pb2 and body:
                crusade_response = battle_pb2.S2C_CRUSADE_RES()
                crusade_response.ParseFromString(body)
                
                if crusade_response.errCode == 200:  # ErrorCode.Default = 200 才是成功
                    print(f"用户 {self.uid} GM讨伐结算成功，章节:{crusade_response.chapterId}，关卡:{crusade_response.levelId}，状态:{crusade_response.status}")
                    
                    # 计算下一关卡ID（响应中的levelId + 1）
                    next_level_id = crusade_response.levelId + 1
                    chapter_id = crusade_response.chapterId
                    if next_level_id > 10:
                        next_level_id = 1
                        chapter_id = chapter_id + 1
                    if chapter_id > 2:
                        return
                    # 等待一下再发送下一个GM请求
                    time.sleep(5)
                    try:
                        # 继续推送下一关卡的GM消息，使用响应中的levelId+1
                        success = self.call_gm_crusade_res(is_win=1, chapter_id=chapter_id, level_id=next_level_id)
                        if success:
                            print(f"用户 {self.uid} 继续推送GM消息成功，下一关卡:{next_level_id}")
                        else:
                            print(f"用户 {self.uid} 继续推送GM消息失败")
                    except Exception as e:
                        print(f"用户 {self.uid} 继续推送GM消息异常: {e}")
                else:
                    print(f"用户 {self.uid} GM讨伐结算失败，错误码: {crusade_response.errCode}")
            else:
                # 模拟模式 - 假设当前关卡成功，下一关卡 = 当前关卡 + 1
                # 在模拟模式中，假设服务端返回的levelId就是我们发送的levelId
               
                    
                print(f"用户 {self.uid} GM讨伐结算成功（模拟")
               
                
        except Exception as e:
            print(f"用户 {self.uid} 处理GM讨伐结算响应失败: {e}")
    
    def _handle_items_response(self, body):
        """处理道具信息响应"""
        try:
            print(f"用户 {self.uid} 收到道具信息响应")
            
            # 解析道具信息响应
            if game_pb2 and body:
                items_response = game_pb2.S2C_ITEMS()
                items_response.ParseFromString(body)
                
                if items_response.errCode == 200:  # ErrorCode.Default = 200 才是成功
                    print(f"用户 {self.uid} 获取道具信息成功，道具数量: {len(items_response.items)}")
                    # 完成初始化流程，用户现在可以进行其他游戏操作
                    print(f"用户 {self.uid} 初始化流程完成，可以开始游戏操作")
                else:
                    print(f"用户 {self.uid} 获取道具信息失败，错误码: {items_response.errCode}")
            else:
                # 模拟模式
                print(f"用户 {self.uid} 获取道具信息成功（模拟）")
                print(f"用户 {self.uid} 初始化流程完成，可以开始游戏操作")
                
        except Exception as e:
            print(f"用户 {self.uid} 处理道具信息响应失败: {e}")
    
    def _handle_enter_game_response(self, body):
        """处理进入游戏响应"""
        try:
            if game_pb2 and body:
                # 解析进入游戏响应
                enter_game_response = game_pb2.S2C_ENTER_GAME()
                enter_game_response.ParseFromString(body)
                print(f"用户 {self.uid} 进入游戏响应: {enter_game_response}")
                
                # 检查错误码
                if enter_game_response.errCode == 200:  # 成功
                    print(f"用户 {self.uid} 进入游戏成功")
                    self.is_role_created = True  # 标记已进入游戏
                    
                    # 等待一下再发送下一个请求
                    time.sleep(5)
                    try:
                        # 发送获取大厅信息命令
                        if build_pb2:
                            home_info_msg = build_pb2.C2S_HOME_INFO()
                            self.send_protobuf_message(self.get_cmd_id('CMD_C2S_HOME_INFO'), home_info_msg)
                        else:
                            self.send_protobuf_message(self.get_cmd_id('CMD_C2S_HOME_INFO'))
                        print(f"用户 {self.uid} 自动发送获取大厅信息命令")
                    except Exception as e:
                        print(f"用户 {self.uid} 发送获取大厅信息命令失败: {e}")
                else:
                    print(f"用户 {self.uid} 进入游戏失败，错误码: {enter_game_response.errCode}")
            else:
                # 模拟模式
                print(f"用户 {self.uid} 进入游戏成功（模拟）")
            
                
        except Exception as e:
            print(f"用户 {self.uid} 处理进入游戏响应失败: {e}")


    def _handle_battle_info_response(self, body):
        """处理战斗信息响应"""
        try:
            print(f"用户 {self.uid} 收到战斗信息响应")
            
            # 解析战斗信息响应
            if battle_pb2 and body:
                battle_info_response = battle_pb2.S2C_BATTLE_INFO()
                battle_info_response.ParseFromString(body)
                
                if battle_info_response.errCode == 200:  # ErrorCode.Default = 200 才是成功
                    print(f"用户 {self.uid} 获取战斗信息成功")
                    # 这里可以根据需要处理战斗信息的具体内容
                    # 比如打印关卡进度等信息
                    print(f"用户 {self.uid} 战斗信息详情: {battle_info_response}")
                    time.sleep(1)
                    try:
                        # 调用GM接口进行讨伐结算
                        chapter_id = battle_info_response.chapterId
                        level_id = battle_info_response.levelId
                        success = self.call_gm_crusade_res(is_win=1, chapter_id=chapter_id, level_id=level_id)
                        if success:
                            print(f"用户 {self.uid} GM接口调用成功")
                        else:
                            print(f"用户 {self.uid} GM接口调用失败")
                    except Exception as e:
                        print(f"用户 {self.uid} GM接口调用异常: {e}")
                else:
                    print(f"用户 {self.uid} 获取战斗信息失败，错误码: {battle_info_response.errCode}")
            else:
                # 模拟模式
                print(f"用户 {self.uid} 获取战斗信息成功（模拟）")
                
        except Exception as e:
            print(f"用户 {self.uid} 处理战斗信息响应失败: {e}")
    def send_protobuf_message(self, cmd, message_data=None):
        """发送protobuf消息"""
        if not self.connected or not self.ws:
            raise LocustError("WebSocket未连接")
        print(f"用户 {self.uid} 发送消息: {cmd}")
        start_time = time.time()
        
        try:
            if dtcommon_pb2:
                # 使用真实的protobuf
                packet = dtcommon_pb2.Packet()
                packet.cmd = int(cmd)  # 确保cmd是int32类型
                
                if message_data:
                    packet.body = message_data.SerializeToString()
                else:
                    packet.body = b''
                
                # 序列化整个包
                serialized_data = packet.SerializeToString()
                
                # 添加包长度前缀 (2字节)
                final_message = serialized_data
                
                print(f"用户 {self.uid} 发送消息详情: cmd={cmd},  serialized_length={len(serialized_data)}")
                
            else:
                # 使用模拟数据进行测试
                mock_data = {
                    "cmd": cmd,
                    "uid": self.uid,
                    "timestamp": int(time.time() * 1000)
                }
                final_message = json.dumps(mock_data).encode('utf-8')
            
            # 发送消息
            self.ws.send(final_message, websocket.ABNF.OPCODE_BINARY)
            
            # 记录发送的消息统计
            send_time = int((time.time() - start_time) * 1000)
            events.request.fire(
                request_type="WebSocket_Send",
                name=f"SEND_CMD_{cmd}",
                response_time=send_time,
                response_length=len(final_message),
                exception=None,
                context={}
            )
                
            return True
                
        except Exception as e:
            send_time = int((time.time() - start_time) * 1000)
            events.request.fire(
                request_type="WebSocket_Send",
                name=f"SEND_CMD_{cmd}",
                response_time=send_time,
                response_length=0,
                exception=e,
                context={}
            )
            raise e
    
    def disconnect(self):
        """断开WebSocket连接"""
        self.connected = False
        
        # 停止心跳线程
        self._stop_heartbeat()
        
        # 关闭WebSocket连接
        if self.ws:
            try:
                self.ws.close()
            except Exception as e:
                print(f"用户 {self.uid} 关闭WebSocket连接时出错: {e}")
        
        # 等待WebSocket线程结束
        if hasattr(self, 'ws_thread') and self.ws_thread and self.ws_thread.is_alive():
            self.ws_thread.join(timeout=2)
            if self.ws_thread.is_alive():
                print(f"用户 {self.uid} WebSocket线程未能正常结束")
        
        print(f"用户 {self.uid} WebSocket连接已断开")
    
    def call_gm_crusade_res(self, is_win=1, chapter_id=1, level_id=1):
        """调用GM接口 - 讨伐结算"""
        try:
            if not (gm_pb2 and battle_pb2):
                print(f"用户 {self.uid} GM接口调用失败: protobuf模块不可用")
                return False
            
            # 创建 C2S_CRUSADE_RES 消息
            crusade_res = battle_pb2.C2S_CRUSADE_RES()
            crusade_res.is_win = is_win        # 1 胜利 2 失败
            crusade_res.chapterId = chapter_id  # 章节
            crusade_res.levelId = level_id      # 关卡
            print(f"用户 {self.uid} 调用GM接口 - 讨伐结算: is_win={is_win}, chapter_id={chapter_id}, level_id={level_id}")
            # 序列化为 bytes
            crusade_res_bytes = crusade_res.SerializeToString()
            
            # 创建 C2S_GM 消息
            gm_msg = gm_pb2.C2S_GM()
            gm_msg.gmType = 0  # 根据您的要求设置为1 (虽然协议中CRUSADE_TYPE=0)
            gm_msg.body = crusade_res_bytes
            
            # 发送GM命令
            success = self.send_protobuf_message(self.get_cmd_id('CMD_C2S_GM'), gm_msg)
            if success:
                print(f"用户 {self.uid} GM讨伐结算调用成功: is_win={is_win}, chapter={chapter_id}, level={level_id}")
            else:
                print(f"用户 {self.uid} GM讨伐结算调用失败")
            return success
            
        except Exception as e:
            print(f"用户 {self.uid} GM讨伐结算调用异常: {e}")
            return False

class GameUser(WebSocketUser):
    """游戏用户压测类"""
    tasks = []  # 空任务列表，因为我们在on_start中执行所有操作
    wait_time = None  # 禁用等待时间
    
    def __init__(self, environment):
        super().__init__(environment)
        self.is_logged_in = False
        self.is_role_created = False
        self.login_attempts = 0
        self.max_login_attempts = 3
    
    def on_start(self):
        """用户开始时的初始化"""
        try:
            # 为每个用户依次分配唯一的UID
            self.uid = self.get_next_uid()
            
            # 检查UID分配是否成功
            if self.uid is None:
                raise LocustError(f"无法分配UID，已超过最大范围 {UID_END}")
            
            # 建立WebSocket连接
            if not self.connect():
                raise LocustError(f"用户 {self.uid} WebSocket连接失败")
            
            # 等待连接完全建立
            timeout = 5
            for _ in range(timeout * 10):
                if self.connected:
                    break
                time.sleep(0.1)
            
            if not self.connected:
                raise LocustError(f"用户 {self.uid} WebSocket连接超时")
            
            # 执行游戏流程：登录 -> 创建角色
            self.execute_game_flow()
            
        except Exception as e:
            print(f"用户 {self.uid} 初始化失败: {e}")
            raise
    
    def on_stop(self):
        """用户停止时的清理"""
        self.disconnect()
    
    def execute_game_flow(self):
        """执行游戏流程：发送登录命令，后续流程由消息处理自动触发"""
        try:
            # 只需要发送登录命令，后续流程会自动进行：
            # 登录成功 -> 自动创建角色 -> 自动获取大厅信息 -> 自动建筑升级(type=1,id=1) -> 
            # 等待S2C_LV_UP_SUCCESS推送 -> 检查等级 -> 继续升级直到15级 -> 自动调用GM接口
            if self.login():
                print(f"用户 {self.uid} 发送登录命令成功，等待服务端响应...")
            else:
                print(f"用户 {self.uid} 发送登录命令失败")
        except Exception as e:
            print(f"用户 {self.uid} 游戏流程执行失败: {e}")
    
    def login(self):
        """用户登录"""
        try:
            if dtcommon_pb2:
                # 使用真实的登录消息 在我本地加好就行啦，然后压测还是用测试环境
                login_msg = dtcommon_pb2.C2S_Login()
                login_msg.uid = self.uid
                login_msg.key = f"test_key_{self.uid}"
                login_msg.version = "1.0.0"
                login_msg.pfid = 1
                print(f"用户 {self.uid} 发送登录消息: {self.get_cmd_id('CMD_C2S_Login')}")
                return self.send_protobuf_message(self.get_cmd_id('CMD_C2S_Login'), login_msg)
            else:
                # 使用模拟登录
                return self.send_protobuf_message(self.get_cmd_id('CMD_C2S_Login'))
        except Exception as e:
            print(f"登录失败: {e}")
            return False
    
    # 心跳现在由独立线程处理，每5秒自动发送
    
    def execute_game_flow(self):
        """执行游戏流程：发送登录命令，后续流程由消息处理自动触发"""
        try:
            # 只需要发送登录命令，后续流程会自动进行：
            # 登录成功 -> 自动创建角色 -> 自动获取大厅信息 -> 自动建筑升级(type=1,id=1) -> 
            # 等待S2C_LV_UP_SUCCESS推送 -> 检查等级 -> 继续升级直到15级 -> 自动调用GM接口
            if self.login():
                print(f"用户 {self.uid} 发送登录命令成功，等待服务端响应...")
            else:
                print(f"用户 {self.uid} 发送登录命令失败")
        except Exception as e:
            print(f"用户 {self.uid} 游戏流程执行失败: {e}")
    
    def test_gm_crusade(self):
        """测试GM讨伐结算接口（手动调用）"""
        if not self.is_role_created:
            return
        
        # 可以根据需要调整参数
        self.call_gm_crusade_res(is_win=1, chapter_id=1, level_id=1)



# 事件监听器
@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    print("WebSocket压力测试开始")
    print(f"目标用户数: {USER_COUNT}")
    print(f"UID范围: {UID_START}-{UID_END}")
    print(f"WebSocket服务器: {WEBSOCKET_URL}")

@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    print("WebSocket压力测试结束")

# 如果直接运行此文件 
if __name__ == "__main__":
    print("请使用以下命令启动压测:")
    print(f"locust -f ws_locustfile.py --users {USER_COUNT} --spawn-rate {SPAWN_RATE}")
    print("")
    print("或者使用Web UI:")
    print("locust -f ws_locustfile.py")
    print("然后打开浏览器访问 http://localhost:8089")
