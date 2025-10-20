#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
启动Web应用的脚本
"""

import os
import sys
import subprocess
import time

def check_port(port):
    """检查端口是否被占用"""
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('localhost', port))
    sock.close()
    return result == 0

def main():
    print("🚀 启动番茄小说排行榜Web管理系统...")
    
    # 检查端口是否被占用
    if check_port(8080):
        print("❌ 端口8080已被占用，请先停止其他应用")
        return
    
    # 检查依赖
    try:
        import flask
        import plotly
        import schedule
        print("✅ 依赖检查通过")
    except ImportError as e:
        print(f"❌ 缺少依赖: {e}")
        print("请运行: pip install flask plotly schedule")
        return
    
    # 启动应用
    print("🌐 启动Web服务器...")
    print("📱 访问地址: http://localhost:8080")
    print("⏹️  按 Ctrl+C 停止服务器")
    print("-" * 50)
    
    try:
        # 启动Flask应用
        os.system("python3 app.py")
    except KeyboardInterrupt:
        print("\n👋 服务器已停止")
    except Exception as e:
        print(f"❌ 启动失败: {e}")

if __name__ == "__main__":
    main()
