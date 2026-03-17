#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask 应用管理器
负责智能管理 web_app.py 的生命周期
"""

import subprocess
import time
import requests
import psutil
from pathlib import Path
from typing import Optional


class AppManager:
    """Flask 应用生命周期管理器"""
    
    def __init__(self, app_path: str = None, port: int = 5001, host: str = 'localhost'):
        """
        初始化应用管理器
        
        Args:
            app_path: web_app.py 的路径，默认为当前目录的上一级
            port: Flask 应用端口
            host: Flask 应用主机
        """
        if app_path is None:
            self.app_path = Path(__file__).parent.parent / 'web_app.py'
        else:
            self.app_path = Path(app_path)
        
        self.port = port
        self.host = host
        self.health_url = f'http://{host}:{port}/'
        self.process: Optional[subprocess.Popen] = None
    
    def check_health(self, timeout: float = 2.0) -> bool:
        """
        检测 Flask 应用是否正常响应
        
        Args:
            timeout: 超时时间（秒）
            
        Returns:
            True 如果应用正常响应，否则 False
        """
        try:
            response = requests.get(self.health_url, timeout=timeout)
            return response.status_code == 200
        except (requests.ConnectionError, requests.Timeout):
            return False
    
    def start_app(self, wait_time: float = 5.0) -> subprocess.Popen:
        """
        启动 Flask 应用
        
        Args:
            wait_time: 启动后等待时间（秒）
            
        Returns:
            subprocess.Popen 对象
        """
        print(f"[AppManager] 正在启动 Flask 应用: {self.app_path}")
        
        # 使用 Python 启动应用
        self.process = subprocess.Popen(
            ['python', str(self.app_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=str(self.app_path.parent)
        )
        
        print(f"[AppManager] 已启动进程 PID: {self.process.pid}")
        print(f"[AppManager] 等待 {wait_time} 秒让应用完全启动...")
        time.sleep(wait_time)
        
        # 验证启动成功
        if self.check_health():
            print(f"[AppManager] ✅ Flask 应用已成功启动并响应")
        else:
            print(f"[AppManager] ⚠️  Flask 应用已启动但尚未响应，可能需要更多时间")
        
        return self.process
    
    def stop_app(self, process: Optional[subprocess.Popen] = None):
        """
        优雅地关闭 Flask 应用
        
        Args:
            process: 要关闭的进程，如果为 None 则关闭 self.process
        """
        if process is None:
            process = self.process
        
        if process is None:
            print("[AppManager] 没有运行中的进程需要关闭")
            return
        
        print(f"[AppManager] 正在关闭进程 PID: {process.pid}")
        
        try:
            # 尝试优雅关闭
            parent = psutil.Process(process.pid)
            for child in parent.children(recursive=True):
                child.terminate()
            parent.terminate()
            
            # 等待进程结束
            try:
                parent.wait(timeout=5)
                print("[AppManager] ✅ 进程已优雅关闭")
            except psutil.TimeoutExpired:
                # 强制kill
                print("[AppManager] 优雅关闭超时，强制终止...")
                for child in parent.children(recursive=True):
                    child.kill()
                parent.kill()
                print("[AppManager] ✅ 进程已强制终止")
        
        except psutil.NoSuchProcess:
            print("[AppManager] 进程已不存在")
        except Exception as e:
            print(f"[AppManager] 关闭进程时出错: {e}")
        finally:
            if process == self.process:
                self.process = None
    
    def restart_app(self, wait_time: float = 5.0) -> subprocess.Popen:
        """
        重启 Flask 应用
        
        Args:
            wait_time: 启动后等待时间（秒）
            
        Returns:
            subprocess.Popen 对象
        """
        print("[AppManager] 正在重启应用...")
        self.stop_app()
        time.sleep(2)  # 等待端口释放
        return self.start_app(wait_time)
    
    def ensure_running(self, max_retries: int = 3) -> bool:
        """
        确保 Flask 应用正常运行，必要时重启
        
        Args:
            max_retries: 最大重试次数
            
        Returns:
            True 如果应用最终正常运行，否则 False
        """
        print("[AppManager] 检查 Flask 应用状态...")
        
        # 先检查当前状态
        if self.check_health():
            print("[AppManager] ✅ 应用已在运行中")
            return True
        
        print("[AppManager] 应用未运行或无响应，尝试启动/重启...")
        
        for attempt in range(1, max_retries + 1):
            print(f"[AppManager] 尝试 {attempt}/{max_retries}...")
            
            # 如果有残留进程，先清理
            if self.process is not None:
                self.stop_app()
                time.sleep(2)
            
            # 启动应用
            self.start_app(wait_time=5.0)
            
            # 检查是否成功
            if self.check_health():
                print(f"[AppManager] ✅ 第 {attempt} 次尝试成功")
                return True
            
            print(f"[AppManager] ❌ 第 {attempt} 次尝试失败")
            if attempt < max_retries:
                print("[AppManager] 2秒后重试...")
                time.sleep(2)
        
        print(f"[AppManager] ❌ 经过 {max_retries} 次尝试，无法启动应用")
        return False
    
    def __enter__(self):
        """上下文管理器入口"""
        self.ensure_running()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出，自动清理"""
        self.stop_app()


if __name__ == '__main__':
    # 简单测试
    print("=== Flask 应用管理器测试 ===\n")
    
    manager = AppManager()
    
    print("1. 测试健康检查...")
    is_healthy = manager.check_health()
    print(f"   结果: {'运行中' if is_healthy else '未运行'}\n")
    
    print("2. 测试确保运行...")
    success = manager.ensure_running()
    print(f"   结果: {'成功' if success else '失败'}\n")
    
    if success:
        print("3. 再次检查健康状态...")
        is_healthy = manager.check_health()
        print(f"   结果: {'运行中' if is_healthy else '未运行'}\n")
        
        print("4. 5秒后关闭应用...")
        time.sleep(5)
        manager.stop_app()
        print("   完成\n")
    
    print("=== 测试完成 ===")
