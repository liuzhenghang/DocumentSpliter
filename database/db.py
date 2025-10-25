import sqlite3
import os

DB_PATH = 'db/database.db'

def get_db_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    return conn

def init_db():
    """初始化数据库，创建表结构"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 文件信息表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS file_info (
            id INTEGER PRIMARY KEY,
            filename TEXT NOT NULL,
            filetype TEXT NOT NULL,
            size INTEGER NOT NULL
        )
    ''')
    
    # 文件内容表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS file_content (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id INTEGER NOT NULL,
            sort INTEGER NOT NULL,
            chapter_name TEXT NOT NULL,
            chapter_full_name TEXT NOT NULL,
            text TEXT NOT NULL,
            FOREIGN KEY (file_id) REFERENCES file_info(id)
        )
    ''')
    
    # 创建索引
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_file_content_file_id 
        ON file_content(file_id)
    ''')
    
    # 拆分进度表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS split_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id INTEGER NOT NULL UNIQUE,
            progress INTEGER NOT NULL DEFAULT 0,
            status INTEGER NOT NULL DEFAULT 0,
            status_name TEXT NOT NULL,
            FOREIGN KEY (file_id) REFERENCES file_info(id)
        )
    ''')
    
    conn.commit()
    conn.close()

