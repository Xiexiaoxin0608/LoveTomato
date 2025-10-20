#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
番茄小说排行榜爬虫
爬取男频新书榜·西方奇幻的数据
"""

import requests
import json
import csv
import re
import time
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import pandas as pd
from playwright.sync_api import sync_playwright
import os

class FanqieScraper:
    def __init__(self):
        self.base_url = "https://fanqienovel.com"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
        # 加载字符映射表
        self.char_map = self.load_character_map()
        
        # 男频新书榜所有分类
        self.categories = [
            {"name": "西方奇幻", "url": "/rank/1_1_1141"},
            {"name": "东方仙侠", "url": "/rank/1_1_1140"},
            {"name": "科幻末世", "url": "/rank/1_1_8"},
            {"name": "都市日常", "url": "/rank/1_1_261"},
            {"name": "都市修真", "url": "/rank/1_1_124"},
            {"name": "都市高武", "url": "/rank/1_1_1014"},
            {"name": "历史古代", "url": "/rank/1_1_273"},
            {"name": "战神赘婿", "url": "/rank/1_1_27"},
            {"name": "都市种田", "url": "/rank/1_1_263"},
            {"name": "传统玄幻", "url": "/rank/1_1_258"},
            {"name": "历史脑洞", "url": "/rank/1_1_272"},
            {"name": "悬疑脑洞", "url": "/rank/1_1_539"},
            {"name": "都市脑洞", "url": "/rank/1_1_262"},
            {"name": "玄幻脑洞", "url": "/rank/1_1_257"},
            {"name": "悬疑灵异", "url": "/rank/1_1_751"},
            {"name": "抗战谍战", "url": "/rank/1_1_504"},
            {"name": "游戏体育", "url": "/rank/1_1_746"},
            {"name": "动漫衍生", "url": "/rank/1_1_718"},
            {"name": "男频衍生", "url": "/rank/1_1_1016"}
        ]
        
        # 测试模式：只爬取前3个分类
        self.test_mode = False
        
    def load_character_map(self):
        """加载字符映射表"""
        char_map = {}
        try:
            with open('/Users/xiaoxin/LoveTomato/woff2/character_map_dc027189e0ba4cd.csv', 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    unicode_dec = int(row['Unicode_Dec'])
                    character = row['Character']
                    char_map[unicode_dec] = character
            print(f"成功加载字符映射表，共 {len(char_map)} 个字符")
        except Exception as e:
            print(f"加载字符映射表失败: {e}")
        return char_map
    
    def decode_text(self, text):
        """解码乱码文本"""
        if not text:
            return text
            
        # 处理可能的乱码字符
        decoded_text = ""
        for char in text:
            char_code = ord(char)
            if char_code in self.char_map:
                decoded_text += self.char_map[char_code]
            else:
                decoded_text += char
        return decoded_text
    
    def scrape_single_category(self, page, category):
        """爬取单个分类的数据"""
        try:
            rank_url = self.base_url + category['url']
            print(f"正在爬取分类: {category['name']} - {rank_url}")
            
            # 访问页面
            page.goto(rank_url, wait_until='networkidle')
            
            # 等待页面加载完成
            page.wait_for_timeout(3000)
            
            # 获取页面内容
            content = page.content()
            
            # 解析HTML
            soup = BeautifulSoup(content, 'html.parser')
            
            # 提取书籍数据
            books = []
            book_items = soup.find_all('div', class_='rank-book-item')
            
            print(f"分类 {category['name']} 找到 {len(book_items)} 本书籍")
            
            for i, item in enumerate(book_items):
                try:
                    book_data = self.extract_book_data(item)
                    if book_data:
                        # 添加分类信息
                        book_data['category'] = category['name']
                        book_data['category_url'] = rank_url
                        books.append(book_data)
                        print(f"  - 提取第 {i+1} 本书: {book_data.get('title', '未知')}")
                except Exception as e:
                    print(f"  - 提取第 {i+1} 本书数据时出错: {e}")
                    continue
            
            return books
            
        except Exception as e:
            print(f"爬取分类 {category['name']} 时出错: {e}")
            return []
    
    def scrape_all_categories(self):
        """爬取所有分类的数据"""
        all_books = []
        seen_books = set()  # 用于去重
        
        # 如果开启测试模式，只爬取前3个分类
        categories_to_scrape = self.categories[:3] if self.test_mode else self.categories
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            
            try:
                for i, category in enumerate(categories_to_scrape):
                    print(f"\n=== 正在爬取第 {i+1}/{len(categories_to_scrape)} 个分类 ===")
                    books = self.scrape_single_category(page, category)
                    
                    # 去重处理
                    for book in books:
                        book_key = f"{book.get('title', '')}_{book.get('author', '')}"
                        if book_key not in seen_books:
                            seen_books.add(book_key)
                            all_books.append(book)
                        else:
                            print(f"  - 发现重复书籍，跳过: {book.get('title', '未知')}")
                    
                    # 添加延迟，避免请求过快
                    if i < len(categories_to_scrape) - 1:
                        print("等待3秒后继续...")
                        page.wait_for_timeout(3000)
                
                return all_books
                
            except Exception as e:
                print(f"爬取过程中出错: {e}")
                return all_books
            finally:
                browser.close()
    
    def scrape_with_playwright(self, single_category=None):
        """使用Playwright爬取数据"""
        if single_category:
            # 爬取单个分类
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                
                try:
                    # 根据分类名找到对应的URL
                    category_info = None
                    for cat in self.categories:
                        if cat['name'] == single_category:
                            category_info = cat
                            break
                    
                    if not category_info:
                        print(f"未找到分类: {single_category}")
                        return []
                    
                    books = self.scrape_single_category(page, category_info)
                    return books
                finally:
                    browser.close()
        else:
            # 爬取所有分类
            return self.scrape_all_categories()
    
    def extract_book_data(self, item):
        """提取单本书的数据"""
        try:
            book_data = {}
            
            # 提取排名
            index_elem = item.find('div', class_='book-item-index')
            if index_elem:
                rank_elem = index_elem.find('h1')
                if rank_elem:
                    book_data['rank'] = rank_elem.get_text().strip()
            
            # 提取书名
            title_elem = item.find('div', class_='title')
            if title_elem:
                title_link = title_elem.find('a')
                if title_link:
                    title = title_link.get_text().strip()
                    book_data['title'] = self.decode_text(title)
                    book_data['book_url'] = urljoin(self.base_url, title_link.get('href', ''))
            
            # 提取作者
            author_elem = item.find('div', class_='author')
            if author_elem:
                author_link = author_elem.find('a')
                if author_link:
                    author = author_link.get_text().strip()
                    book_data['author'] = self.decode_text(author)
                    book_data['author_url'] = urljoin(self.base_url, author_link.get('href', ''))
            
            # 提取简介
            desc_elem = item.find('div', class_='desc')
            if desc_elem:
                desc = desc_elem.get_text().strip()
                book_data['description'] = self.decode_text(desc)
            
            # 提取在读数
            footer_elem = item.find('div', class_='book-item-footer')
            if footer_elem:
                count_elem = footer_elem.find('span', class_='book-item-count')
                if count_elem:
                    count_text = count_elem.get_text().strip()
                    # 提取数字
                    count_match = re.search(r'(\d+\.?\d*)万?', count_text)
                    if count_match:
                        count_value = float(count_match.group(1))
                        if '万' in count_text:
                            count_value *= 10000
                        book_data['read_count'] = int(count_value)
                
                # 提取状态
                status_elem = footer_elem.find('span', class_='book-item-footer-status')
                if status_elem:
                    book_data['status'] = status_elem.get_text().strip()
                
                # 提取最近更新
                last_chapter_elem = footer_elem.find('a', class_='chapter')
                if last_chapter_elem:
                    book_data['last_chapter'] = self.decode_text(last_chapter_elem.get_text().strip())
                    book_data['chapter_url'] = urljoin(self.base_url, last_chapter_elem.get('href', ''))
                
                # 提取更新时间
                time_elem = footer_elem.find('span', class_='book-item-footer-time')
                if time_elem:
                    book_data['update_time'] = time_elem.get_text().strip()
            
            # 提取封面图片
            cover_elem = item.find('div', class_='book-cover')
            if cover_elem:
                img_elem = cover_elem.find('img')
                if img_elem:
                    book_data['cover_url'] = img_elem.get('src', '')
                    book_data['cover_alt'] = self.decode_text(img_elem.get('alt', ''))
            
            return book_data
            
        except Exception as e:
            print(f"提取书籍数据时出错: {e}")
            return None
    
    def save_to_csv(self, books, filename='fanqie_books.csv'):
        """保存数据到CSV文件"""
        if not books:
            print("没有数据可保存")
            return
        
        try:
            df = pd.DataFrame(books)
            df.to_csv(filename, index=False, encoding='utf-8-sig')
            print(f"数据已保存到 {filename}")
        except Exception as e:
            print(f"保存CSV文件时出错: {e}")
    
    def save_to_json(self, books, filename='fanqie_books.json'):
        """保存数据到JSON文件"""
        if not books:
            print("没有数据可保存")
            return
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(books, f, ensure_ascii=False, indent=2)
            print(f"数据已保存到 {filename}")
        except Exception as e:
            print(f"保存JSON文件时出错: {e}")
    
    def run(self, all_categories=True, specific_category=None):
        """运行爬虫"""
        if all_categories:
            print("开始爬取番茄小说男频新书榜所有分类...")
            print(f"共 {len(self.categories)} 个分类")
            for i, cat in enumerate(self.categories):
                print(f"  {i+1}. {cat['name']}")
        else:
            print(f"开始爬取特定分类: {specific_category}")
        
        # 使用Playwright爬取数据
        books = self.scrape_with_playwright(single_category=specific_category if not all_categories else None)
        
        if books:
            print(f"\n成功爬取 {len(books)} 本书籍数据")
            
            # 按分类统计
            category_stats = {}
            for book in books:
                category = book.get('category', '未知')
                category_stats[category] = category_stats.get(category, 0) + 1
            
            print("\n各分类统计:")
            for category, count in sorted(category_stats.items()):
                print(f"  {category}: {count} 本")
            
            # 显示前几本书的信息
            print(f"\n前5本书籍信息:")
            for i, book in enumerate(books[:5]):
                print(f"\n第 {i+1} 本书:")
                print(f"  分类: {book.get('category', '未知')}")
                print(f"  排名: {book.get('rank', '未知')}")
                print(f"  书名: {book.get('title', '未知')}")
                print(f"  作者: {book.get('author', '未知')}")
                print(f"  在读数: {book.get('read_count', '未知')}")
                print(f"  状态: {book.get('status', '未知')}")
                print(f"  简介: {book.get('description', '未知')[:100]}...")
            
            # 保存数据
            filename_prefix = "fanqie_all_categories" if all_categories else f"fanqie_{specific_category}"
            self.save_to_csv(books, f"{filename_prefix}.csv")
            self.save_to_json(books, f"{filename_prefix}.json")
            
            return books
        else:
            print("未能获取到数据")
            return []

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='番茄小说排行榜爬虫')
    parser.add_argument('--all', action='store_true', help='爬取所有分类（默认）')
    parser.add_argument('--category', type=str, help='爬取指定分类')
    parser.add_argument('--list-categories', action='store_true', help='列出所有可用分类')
    parser.add_argument('--test', action='store_true', help='测试模式，只爬取前3个分类')
    
    args = parser.parse_args()
    
    scraper = FanqieScraper()
    
    # 设置测试模式
    if args.test:
        scraper.test_mode = True
        print("测试模式：只爬取前3个分类")
    
    if args.list_categories:
        print("可用的分类:")
        for i, cat in enumerate(scraper.categories):
            print(f"  {i+1}. {cat['name']}")
        return
    
    if args.category:
        books = scraper.run(all_categories=False, specific_category=args.category)
    else:
        books = scraper.run(all_categories=True)
    
    if books:
        print(f"\n爬取完成！共获取 {len(books)} 本书籍数据")
    else:
        print("爬取失败")

if __name__ == "__main__":
    main()
