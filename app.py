#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
番茄小说排行榜Web管理应用
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
import json
import csv
import os
import pandas as pd
from datetime import datetime, timedelta
import threading
import time
import schedule
from fanqie_scraper import FanqieScraper
import plotly.graph_objs as go
import plotly.express as px
import plotly.utils
import json
from collections import defaultdict
import sqlite3

app = Flask(__name__)
app.secret_key = 'fanqie_scraper_secret_key_2024'

# 全局变量
scraper = FanqieScraper()
scheduler_running = False
scheduler_thread = None

# 数据库初始化
def init_db():
    """初始化数据库"""
    conn = sqlite3.connect('fanqie_data.db')
    cursor = conn.cursor()
    
    # 创建书籍数据表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rank TEXT,
            title TEXT,
            author TEXT,
            description TEXT,
            read_count INTEGER,
            status TEXT,
            last_chapter TEXT,
            update_time TEXT,
            cover_url TEXT,
            book_url TEXT,
            author_url TEXT,
            chapter_url TEXT,
            category TEXT,
            category_url TEXT,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 创建爬取历史表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS scrape_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            books_count INTEGER,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT
        )
    ''')
    
    conn.commit()
    conn.close()

def save_books_to_db(books, category='all'):
    """保存书籍数据到数据库（支持去重和增量更新）"""
    conn = sqlite3.connect('fanqie_data.db')
    cursor = conn.cursor()
    
    saved_count = 0
    updated_count = 0
    
    for book in books:
        # 检查是否已存在相同的书籍（基于书名和作者）
        cursor.execute('''
            SELECT id, read_count, scraped_at FROM books 
            WHERE title = ? AND author = ? AND category = ?
        ''', (book.get('title', ''), book.get('author', ''), book.get('category', category)))
        
        existing = cursor.fetchone()
        
        if existing:
            # 书籍已存在，检查是否需要更新
            book_id, old_read_count, old_scraped_at = existing
            new_read_count = book.get('read_count', 0)
            
            # 如果数据有变化，则更新
            if (new_read_count != old_read_count or 
                book.get('last_chapter', '') != '' or 
                book.get('update_time', '') != ''):
                
                cursor.execute('''
                    UPDATE books SET 
                        rank = ?, description = ?, read_count = ?, status = ?, 
                        last_chapter = ?, update_time = ?, cover_url = ?, 
                        book_url = ?, author_url = ?, chapter_url = ?, 
                        category_url = ?, scraped_at = ?
                    WHERE id = ?
                ''', (
                    book.get('rank', ''),
                    book.get('description', ''),
                    new_read_count,
                    book.get('status', ''),
                    book.get('last_chapter', ''),
                    book.get('update_time', ''),
                    book.get('cover_url', ''),
                    book.get('book_url', ''),
                    book.get('author_url', ''),
                    book.get('chapter_url', ''),
                    book.get('category_url', ''),
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    book_id
                ))
                updated_count += 1
        else:
            # 新书籍，插入
            cursor.execute('''
                INSERT INTO books (rank, title, author, description, read_count, status, 
                                 last_chapter, update_time, cover_url, book_url, author_url, 
                                 chapter_url, category, category_url, scraped_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                book.get('rank', ''),
                book.get('title', ''),
                book.get('author', ''),
                book.get('description', ''),
                book.get('read_count', 0),
                book.get('status', ''),
                book.get('last_chapter', ''),
                book.get('update_time', ''),
                book.get('cover_url', ''),
                book.get('book_url', ''),
                book.get('author_url', ''),
                book.get('chapter_url', ''),
                book.get('category', category),
                book.get('category_url', ''),
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ))
            saved_count += 1
    
    # 记录爬取历史
    cursor.execute('''
        INSERT INTO scrape_history (category, books_count, scraped_at, status)
        VALUES (?, ?, ?, ?)
    ''', (category, len(books), datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'success'))
    
    conn.commit()
    conn.close()
    
    print(f"数据保存完成: 新增 {saved_count} 本，更新 {updated_count} 本")
    return saved_count, updated_count

def get_books_from_db(category=None, limit=None, global_ranking=False):
    """从数据库获取书籍数据"""
    conn = sqlite3.connect('fanqie_data.db')
    cursor = conn.cursor()
    
    if global_ranking:
        # 全分类统一排名，按在读数排序
        if category and category != 'all':
            if limit:
                cursor.execute('SELECT * FROM books WHERE category = ? ORDER BY CAST(read_count AS INTEGER) DESC LIMIT ?', (category, limit))
            else:
                cursor.execute('SELECT * FROM books WHERE category = ? ORDER BY CAST(read_count AS INTEGER) DESC', (category,))
        else:
            if limit:
                cursor.execute('SELECT * FROM books ORDER BY CAST(read_count AS INTEGER) DESC LIMIT ?', (limit,))
            else:
                cursor.execute('SELECT * FROM books ORDER BY CAST(read_count AS INTEGER) DESC')
    else:
        # 按爬取时间排序（原有逻辑）
        if category and category != 'all':
            if limit:
                cursor.execute('SELECT * FROM books WHERE category = ? ORDER BY scraped_at DESC LIMIT ?', (category, limit))
            else:
                cursor.execute('SELECT * FROM books WHERE category = ? ORDER BY scraped_at DESC', (category,))
        else:
            if limit:
                cursor.execute('SELECT * FROM books ORDER BY scraped_at DESC LIMIT ?', (limit,))
            else:
                cursor.execute('SELECT * FROM books ORDER BY scraped_at DESC')
    
    columns = [description[0] for description in cursor.description]
    books = [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    # 如果是全分类排名，重新计算排名
    if global_ranking and books:
        for i, book in enumerate(books):
            book['global_rank'] = i + 1
    
    conn.close()
    return books

def get_scrape_history():
    """获取爬取历史"""
    conn = sqlite3.connect('fanqie_data.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT category, books_count, scraped_at, status 
        FROM scrape_history 
        ORDER BY scraped_at DESC 
        LIMIT 50
    ''')
    
    columns = [description[0] for description in cursor.description]
    history = [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    conn.close()
    return history

def get_category_stats():
    """获取分类统计"""
    conn = sqlite3.connect('fanqie_data.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT category, COUNT(*) as count, MAX(scraped_at) as last_update
        FROM books 
        GROUP BY category 
        ORDER BY count DESC
    ''')
    
    columns = [description[0] for description in cursor.description]
    stats = [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    conn.close()
    return stats

@app.route('/')
def index():
    """首页"""
    # 获取最新数据统计
    stats = get_category_stats()
    history = get_scrape_history()[:10]  # 最近10次爬取记录
    
    return render_template('index.html', stats=stats, history=history)

@app.route('/books')
def books():
    """书籍列表页面"""
    category = request.args.get('category', 'all')
    page = int(request.args.get('page', 1))
    ranking = request.args.get('ranking', 'time')  # time 或 global
    per_page = 20
    
    # 根据排名类型获取数据
    if ranking == 'global':
        books_data = get_books_from_db(category if category != 'all' else None, global_ranking=True)
    else:
        books_data = get_books_from_db(category if category != 'all' else None, global_ranking=False)
    
    # 分页
    total = len(books_data)
    start = (page - 1) * per_page
    end = start + per_page
    books_page = books_data[start:end]
    
    # 计算分页信息
    total_pages = (total + per_page - 1) // per_page
    
    return render_template('books.html', 
                         books=books_page, 
                         category=category,
                         page=page,
                         total_pages=total_pages,
                         total=total,
                         ranking=ranking)

@app.route('/scrape', methods=['GET', 'POST'])
def scrape_data():
    """爬取数据"""
    if request.method == 'POST':
        data = request.get_json()
        category = data.get('category', 'all')
        test_mode = data.get('test_mode', False)
        
        try:
            if category == 'all':
                if test_mode:
                    scraper.test_mode = True
                books = scraper.run(all_categories=True)
            else:
                books = scraper.run(all_categories=False, specific_category=category)
            
            if books:
                # 保存到数据库
                save_books_to_db(books, category)
                
                return jsonify({
                    'success': True,
                    'message': f'成功爬取 {len(books)} 本书籍数据',
                    'books_count': len(books)
                })
            else:
                return jsonify({
                    'success': False,
                    'message': '爬取失败，未获取到数据'
                })
                
        except Exception as e:
            return jsonify({
                'success': False,
                'message': f'爬取过程中出错: {str(e)}'
            })
    
    return render_template('scrape.html')

@app.route('/schedule', methods=['GET', 'POST'])
def schedule_scrape():
    """定时爬取设置"""
    if request.method == 'POST':
        data = request.get_json()
        time_str = data.get('time')
        category = data.get('category', 'all')
        enabled = data.get('enabled', False)
        
        # 清除现有任务
        schedule.clear()
        
        if enabled and time_str:
            # 添加定时任务
            schedule.every().day.at(time_str).do(run_scheduled_scrape, category)
            
            # 启动调度器线程
            global scheduler_running, scheduler_thread
            if not scheduler_running:
                scheduler_running = True
                scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
                scheduler_thread.start()
            
            return jsonify({
                'success': True,
                'message': f'定时任务已设置: 每天 {time_str} 爬取 {category} 分类'
            })
        else:
            scheduler_running = False
            return jsonify({
                'success': True,
                'message': '定时任务已取消'
            })
    
    return render_template('schedule.html')

def run_scheduled_scrape(category):
    """执行定时爬取"""
    try:
        if category == 'all':
            books = scraper.run(all_categories=True)
        else:
            books = scraper.run(all_categories=False, specific_category=category)
        
        if books:
            save_books_to_db(books, category)
            print(f"定时爬取完成: {category}, 获取 {len(books)} 本书籍")
        else:
            print(f"定时爬取失败: {category}")
            
    except Exception as e:
        print(f"定时爬取出错: {e}")

def run_scheduler():
    """运行调度器"""
    global scheduler_running
    while scheduler_running:
        schedule.run_pending()
        time.sleep(60)  # 每分钟检查一次

@app.route('/analytics')
def analytics():
    """数据分析页面"""
    return render_template('analytics.html')

def create_charts(books_data):
    """创建图表数据"""
    charts = {}
    
    try:
        # 1. 分类分布饼图
        category_counts = defaultdict(int)
        for book in books_data:
            category_counts[book.get('category', '未知')] += 1
        
        if category_counts:
            category_fig = px.pie(
                values=list(category_counts.values()),
                names=list(category_counts.keys()),
                title="分类分布"
            )
            charts['category_pie'] = json.dumps(category_fig, cls=plotly.utils.PlotlyJSONEncoder)
        else:
            charts['category_pie'] = json.dumps({"data": [], "layout": {"title": "暂无数据"}})
        
        # 2. 单本书籍在读数趋势图（选择在读数最高的前10本书）
        df = pd.DataFrame(books_data)
        if not df.empty and 'read_count' in df.columns:
            df['read_count'] = pd.to_numeric(df['read_count'], errors='coerce')
            # 选择在读数最高的前10本书
            top_books = df.nlargest(10, 'read_count')
            
            # 创建趋势图，显示每本书的在读数
            trend_fig = px.bar(
                top_books, 
                x='title', 
                y='read_count',
                title="热门书籍在读数排行（前10名）",
                labels={'read_count': '在读数', 'title': '书名'}
            )
            # 旋转x轴标签以避免重叠
            trend_fig.update_layout(xaxis_tickangle=-45)
            charts['trend_line'] = json.dumps(trend_fig, cls=plotly.utils.PlotlyJSONEncoder)
        else:
            charts['trend_line'] = json.dumps({"data": [], "layout": {"title": "暂无数据"}})
        
        # 3. 在读数分布直方图
        if not df.empty and 'read_count' in df.columns:
            df['read_count'] = pd.to_numeric(df['read_count'], errors='coerce')
            read_count_fig = px.histogram(
                df, 
                x='read_count', 
                title="在读数分布",
                nbins=20
            )
            charts['read_count_hist'] = json.dumps(read_count_fig, cls=plotly.utils.PlotlyJSONEncoder)
        else:
            charts['read_count_hist'] = json.dumps({"data": [], "layout": {"title": "暂无数据"}})
        
        # 4. 热门作者排行
        if not df.empty and 'author' in df.columns:
            author_counts = df['author'].value_counts().head(10)
            if not author_counts.empty:
                author_fig = px.bar(
                    x=author_counts.index,
                    y=author_counts.values,
                    orientation='h',
                    title="热门作者排行"
                )
                charts['author_ranking'] = json.dumps(author_fig, cls=plotly.utils.PlotlyJSONEncoder)
            else:
                charts['author_ranking'] = json.dumps({"data": [], "layout": {"title": "暂无作者数据"}})
        else:
            charts['author_ranking'] = json.dumps({"data": [], "layout": {"title": "暂无数据"}})
        
    except Exception as e:
        print(f"创建图表时出错: {e}")
        # 返回空图表
        charts = {
            'category_pie': json.dumps({"data": [], "layout": {"title": "数据加载失败"}}),
            'trend_line': json.dumps({"data": [], "layout": {"title": "数据加载失败"}}),
            'read_count_hist': json.dumps({"data": [], "layout": {"title": "数据加载失败"}}),
            'author_ranking': json.dumps({"data": [], "layout": {"title": "数据加载失败"}})
        }
    
    return charts

@app.route('/api/books')
def api_books():
    """API: 获取书籍数据"""
    category = request.args.get('category', 'all')
    limit = request.args.get('limit', type=int)
    ranking = request.args.get('ranking', 'global')  # 默认使用全分类排名
    
    books = get_books_from_db(category, limit, global_ranking=(ranking == 'global'))
    return jsonify(books)

@app.route('/api/book-trend/<int:book_id>')
def api_book_trend(book_id):
    """API: 获取单本书籍的历史趋势数据"""
    conn = sqlite3.connect('fanqie_data.db')
    cursor = conn.cursor()
    
    # 获取书籍基本信息
    cursor.execute('SELECT title, author FROM books WHERE id = ?', (book_id,))
    book_info = cursor.fetchone()
    
    if not book_info:
        conn.close()
        return jsonify([])
    
    # 获取该书籍的历史数据（按时间排序）
    cursor.execute('''
        SELECT read_count, scraped_at, title, author 
        FROM books 
        WHERE title = ? AND author = ?
        ORDER BY scraped_at ASC
    ''', (book_info[0], book_info[1]))
    
    history_data = []
    for row in cursor.fetchall():
        history_data.append({
            'read_count': row[0],
            'scraped_at': row[1],
            'title': row[2],
            'author': row[3]
        })
    
    conn.close()
    return jsonify(history_data)

@app.route('/api/stats')
def api_stats():
    """API: 获取统计信息"""
    stats = get_category_stats()
    history = get_scrape_history()[:10]
    
    return jsonify({
        'category_stats': stats,
        'recent_history': history
    })

@app.route('/api/delete', methods=['POST'])
def api_delete():
    """API: 删除数据"""
    data = request.get_json()
    delete_type = data.get('type', 'all')  # all, category, book
    target = data.get('target', '')
    
    conn = sqlite3.connect('fanqie_data.db')
    cursor = conn.cursor()
    
    try:
        if delete_type == 'all':
            # 删除所有数据
            cursor.execute('DELETE FROM books')
            deleted_books = cursor.rowcount
            cursor.execute('DELETE FROM scrape_history')
            deleted_history = cursor.rowcount
            message = f"已删除所有数据，书籍 {deleted_books} 条，历史 {deleted_history} 条"
            
        elif delete_type == 'category':
            # 删除指定分类的数据
            cursor.execute('DELETE FROM books WHERE category = ?', (target,))
            deleted_books = cursor.rowcount
            cursor.execute('DELETE FROM scrape_history WHERE category = ?', (target,))
            deleted_history = cursor.rowcount
            message = f"已删除分类 '{target}' 的数据，书籍 {deleted_books} 条，历史 {deleted_history} 条"
            
        elif delete_type == 'book':
            # 删除指定书籍
            cursor.execute('DELETE FROM books WHERE id = ?', (target,))
            deleted_count = cursor.rowcount
            message = f"已删除书籍，共 {deleted_count} 条记录"
            
        else:
            return jsonify({'success': False, 'message': '无效的删除类型'})
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True, 
            'message': message,
            'deleted_count': deleted_books if delete_type != 'book' else deleted_count
        })
        
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'success': False, 'message': f'删除失败: {str(e)}'})

if __name__ == '__main__':
    # 初始化数据库
    init_db()
    
    # 启动应用
    app.run(debug=True, host='0.0.0.0', port=8080)
