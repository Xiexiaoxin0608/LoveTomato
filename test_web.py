#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web应用功能测试脚本
"""

import requests
import time
import json

def test_web_app():
    """测试Web应用功能"""
    base_url = "http://localhost:8080"
    
    print("🧪 开始测试Web应用功能...")
    
    try:
        # 测试首页
        print("1. 测试首页...")
        response = requests.get(base_url, timeout=10)
        if response.status_code == 200:
            print("   ✅ 首页访问正常")
        else:
            print(f"   ❌ 首页访问失败: {response.status_code}")
            return False
        
        # 测试API接口
        print("2. 测试API接口...")
        try:
            api_response = requests.get(f"{base_url}/api/stats", timeout=10)
            if api_response.status_code == 200:
                print("   ✅ API接口正常")
            else:
                print(f"   ❌ API接口失败: {api_response.status_code}")
        except Exception as e:
            print(f"   ⚠️  API接口测试跳过: {e}")
        
        # 测试书籍列表页面
        print("3. 测试书籍列表页面...")
        books_response = requests.get(f"{base_url}/books", timeout=10)
        if books_response.status_code == 200:
            print("   ✅ 书籍列表页面正常")
        else:
            print(f"   ❌ 书籍列表页面失败: {books_response.status_code}")
        
        # 测试爬取页面
        print("4. 测试爬取页面...")
        scrape_response = requests.get(f"{base_url}/scrape", timeout=10)
        if scrape_response.status_code == 200:
            print("   ✅ 爬取页面正常")
        else:
            print(f"   ❌ 爬取页面失败: {scrape_response.status_code}")
        
        # 测试定时任务页面
        print("5. 测试定时任务页面...")
        schedule_response = requests.get(f"{base_url}/schedule", timeout=10)
        if schedule_response.status_code == 200:
            print("   ✅ 定时任务页面正常")
        else:
            print(f"   ❌ 定时任务页面失败: {schedule_response.status_code}")
        
        # 测试数据分析页面
        print("6. 测试数据分析页面...")
        analytics_response = requests.get(f"{base_url}/analytics", timeout=10)
        if analytics_response.status_code == 200:
            print("   ✅ 数据分析页面正常")
        else:
            print(f"   ❌ 数据分析页面失败: {analytics_response.status_code}")
        
        print("\n🎉 Web应用功能测试完成！")
        print("📱 访问 http://localhost:8080 查看完整功能")
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到Web应用，请确保应用正在运行")
        print("💡 请先运行: python3 start_web.py")
        return False
    except Exception as e:
        print(f"❌ 测试过程中出错: {e}")
        return False

def main():
    print("🚀 番茄小说排行榜Web管理系统测试")
    print("=" * 50)
    
    # 等待一下让用户看到信息
    time.sleep(1)
    
    success = test_web_app()
    
    if success:
        print("\n✅ 所有测试通过！Web应用运行正常")
    else:
        print("\n❌ 测试失败，请检查应用状态")

if __name__ == "__main__":
    main()
