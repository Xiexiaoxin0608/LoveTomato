# 番茄小说排行榜爬虫

## 项目简介

这是一个用于爬取番茄小说排行榜数据的Python爬虫项目，专门针对男频新书榜·西方奇幻分类。

## 功能特性

### 核心功能
- 🚀 使用Playwright自动化浏览器，处理动态加载内容
- 🔤 智能字符映射，解决乱码问题
- 📊 提取完整的书籍信息（书名、作者、简介、在读数等）
- 💾 支持CSV和JSON两种数据格式输出
- 🛡️ 反反爬虫机制，模拟真实用户行为

### Web管理功能
- 🌐 现代化Web管理界面
- 📈 实时数据可视化图表
- ⏰ 自定义定时爬取任务
- 📊 数据趋势分析和统计
- 🔍 分类筛选和搜索功能
- 📱 响应式设计，支持移动端

## 数据字段

爬取的数据包含以下字段：

- `rank`: 排名
- `title`: 书名
- `author`: 作者
- `description`: 简介
- `read_count`: 在读数
- `status`: 状态（连载中/已完结）
- `last_chapter`: 最近更新章节
- `update_time`: 更新时间
- `cover_url`: 封面图片URL
- `book_url`: 书籍详情页URL
- `author_url`: 作者页面URL
- `chapter_url`: 章节阅读URL
- `category`: 分类名称（多分类模式）
- `category_url`: 分类页面URL（多分类模式）

## 支持分类

目前支持19个男频新书榜分类：

1. 西方奇幻
2. 东方仙侠
3. 科幻末世
4. 都市日常
5. 都市修真
6. 都市高武
7. 历史古代
8. 战神赘婿
9. 都市种田
10. 传统玄幻
11. 历史脑洞
12. 悬疑脑洞
13. 都市脑洞
14. 玄幻脑洞
15. 悬疑灵异
16. 抗战谍战
17. 游戏体育
18. 动漫衍生
19. 男频衍生

## 安装依赖

```bash
pip install -r requirements.txt
playwright install chromium
```

## 使用方法

### Web管理界面（推荐）

```bash
# 启动Web管理系统
python3 start_web.py

# 或者直接启动
python3 app.py
```

然后访问 http://localhost:8080 使用Web界面管理数据。

### 命令行用法

```bash
# 爬取所有分类（默认）
python3 fanqie_scraper.py

# 测试模式：只爬取前3个分类
python3 fanqie_scraper.py --test

# 爬取指定分类
python3 fanqie_scraper.py --category "西方奇幻"

# 查看所有可用分类
python3 fanqie_scraper.py --list-categories
```

### 命令行参数

- `--all`: 爬取所有分类（默认行为）
- `--category <分类名>`: 爬取指定分类
- `--list-categories`: 列出所有可用分类
- `--test`: 测试模式，只爬取前3个分类

## 输出文件

根据运行模式生成不同的文件：

- **所有分类模式**: `fanqie_all_categories.csv` 和 `fanqie_all_categories.json`
- **单分类模式**: `fanqie_<分类名>.csv` 和 `fanqie_<分类名>.json`
- **测试模式**: `fanqie_all_categories.csv` 和 `fanqie_all_categories.json`（仅前3个分类）

## Web管理界面功能

### 主要页面
1. **首页**: 数据统计概览，快速操作入口
2. **书籍列表**: 浏览所有爬取的书籍，支持分类筛选和分页
3. **数据爬取**: 手动触发数据爬取，支持全部分类或指定分类
4. **定时任务**: 设置自动定时爬取，支持自定义时间和分类
5. **数据分析**: 数据可视化图表，包括：
   - 分类分布饼图
   - 在读数趋势图
   - 在读数分布直方图
   - 热门作者排行

### 数据管理
- **SQLite数据库**: 自动存储爬取数据
- **数据去重**: 自动去除重复书籍
- **历史记录**: 保存爬取历史和统计信息
- **实时更新**: 支持增量数据更新

## 技术栈

- **Python 3.8+**
- **Flask**: Web框架
- **Playwright**: 浏览器自动化
- **BeautifulSoup4**: HTML解析
- **Pandas**: 数据处理
- **Plotly**: 数据可视化
- **SQLite**: 数据存储
- **Schedule**: 定时任务
- **Bootstrap**: 前端UI框架

## 字符映射

项目使用自定义字符映射表解决乱码问题，映射表文件位于：
`/woff2/character_map_dc027189e0ba4cd.csv`

## 注意事项

1. 请遵守网站的robots.txt和使用条款
2. 建议设置合理的请求间隔，避免对服务器造成压力
3. 网站结构可能会发生变化，需要相应调整爬虫代码

## 示例输出

```json
{
  "rank": "01",
  "title": "魔王军分老婆，我抽到了教廷圣女",
  "author": "余音廖廖",
  "read_count": 237000,
  "status": "连载中",
  "description": "坏消息：穿越到剑与魔法的异世界..."
}
```

## 许可证

本项目仅供学习和研究使用。
