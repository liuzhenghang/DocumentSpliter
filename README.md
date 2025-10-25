一个基于Flask的文档拆分工具，支持上传doc、docx、pdf文件，并将其按照章节拆分为文本列表，保存到SQLite数据库。

## 项目结构

```
DocumentSpliter/
├── app.py                          # Flask主程序，包含上传和查询API
├── requirements.txt                # 依赖包
├── .gitignore                      # Git忽略文件
├── Dockerfile                      # Docker镜像构建文件
├── docker-compose.yml              # Docker Compose配置文件
├── database/
│   ├── __init__.py
│   └── db.py                       # 数据库初始化和连接
├── utils/
│   ├── __init__.py
│   └── snowflake.py               # 雪花ID生成器
├── parsers/
│   ├── __init__.py
│   └── document_parser.py         # 文档解析器（doc/docx/pdf）
└── tasks/
    ├── __init__.py
    └── split_task.py              # 异步拆分任务
```

## 主要功能

1. **上传API** (`POST /upload`)：
   - 接收doc、docx、pdf文件
   - 用雪花ID算法生成文件ID
   - 保存文件到`files`目录
   - 文件信息存入数据库
   - 异步启动拆分任务

2. **查询API** (`GET /query/<file_id>`)：
   - 查询拆分进度
   - 未完成返回进度信息
   - 完成后返回章节列表

3. **数据库表**：
   - `file_info`：文件信息表
   - `file_content`：文件内容表
   - `split_progress`：拆分进度表

4. **文档解析**：
   - DOCX：通过`python-docx`解析，识别标题样式和章节
   - DOC：通过`olefile`读取旧版Word格式 (简化处理)
   - PDF：通过`PyPDF2`提取文本并识别章节

5. **章节识别**：
   - 识别"第X章"、"第X节"等格式
   - 识别数字编号（1.1、1.1.1等）
   - 识别中文编号（一、二、三等）
   - 维护章节层级和完整路径

## 启动方式

### 1. 本地启动

```bash
pip install -r requirements.txt
python app.py
```

服务会在 `http://localhost:5000` 启动。

### 2. Docker 启动

```bash
# 构建并启动
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

服务启动后访问 `http://localhost:5000`，文件和数据库会保存在本地的`files`和`db`目录。

## 接口文档

### 1. 上传文件

- **URL:** `/upload`
- **方法:** `POST`
- **说明:** 上传doc、docx、pdf文件，服务器会生成文件ID，保存文件信息到数据库，并异步启动拆分任务。
- **请求体:**
  - `file`: (文件) 要上传的文档文件。
- **响应 (成功 - 200 OK):**
```json
{
  "id": 1234567890123456789,
  "filename": "your_document.docx",
  "filetype": "docx",
  "size": 123456
}
```
- **响应 (失败 - 400 Bad Request):**
  - 没有文件
```json
{
  "error": "没有文件"
}
```
  - 文件名为空
```json
{
  "error": "文件名为空"
}
```
  - 不支持的文件格式
```json
{
  "error": "不支持的文件格式，仅支持doc、docx、pdf"
}
```

### 2. 查询文件拆分进度和内容

- **URL:** `/query/<file_id>`
- **方法:** `GET`
- **说明:** 根据文件ID查询文档拆分进度。如果拆分完成（进度100%），则返回拆分后的章节内容列表。
- **URL参数:**
  - `file_id`: (整数) 通过上传接口获取到的文件唯一ID。
- **响应 (未完成 - 200 OK):**
```json
{
  "file_id": 1234567890123456789,
  "progress": 50,
  "status": 1,
  "status_name": "解析中"
}
```
- **响应 (完成 - 200 OK):**
```json
{
  "file_id": 1234567890123456789,
  "progress": 100,
  "status": 2,
  "status_name": "完成",
  "contents": [
    {
      "sort": 0,
      "chapter_name": "第一章",
      "chapter_full_name": "第一章 介绍",
      "text": "这是第一章的内容..."
    },
    {
      "sort": 1,
      "chapter_name": "第一节",
      "chapter_full_name": "第一章 介绍 > 第一节 概述",
      "text": "这是第一节的内容..."
    }
  ]
}
```
- **响应 (失败 - 404 Not Found):**
  - 文件不存在
```json
{
  "error": "文件不存在"
}
```
