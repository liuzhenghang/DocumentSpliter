import threading
from database.db import get_db_connection
from parsers.document_parser import get_parser

def split_document_task(file_id, filepath, filetype):
    """文档拆分任务"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # 更新状态为处理中
        cursor.execute('''
            UPDATE split_progress
            SET progress = ?, status = ?, status_name = ?
            WHERE file_id = ?
        ''', (0, 1, '解析中', file_id))
        conn.commit()
        
        # 获取解析器
        parser = get_parser(filepath, filetype)
        
        # 解析文档
        chapters = parser.parse()
        
        if not chapters:
            # 如果没有解析到章节，设置错误状态
            cursor.execute('''
                UPDATE split_progress
                SET progress = 0, status = -1, status_name = ?
                WHERE file_id = ?
            ''', ('解析失败：未找到章节', file_id))
            conn.commit()
            conn.close()
            return
        
        total_chapters = len(chapters)
        
        # 保存章节到数据库
        for idx, chapter in enumerate(chapters):
            cursor.execute('''
                INSERT INTO file_content (file_id, sort, chapter_name, chapter_full_name, text)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                file_id,
                chapter['sort'],
                chapter['chapter_name'],
                chapter['chapter_full_name'],
                chapter['text']
            ))
            
            # 更新进度
            progress = int((idx + 1) / total_chapters * 100)
            cursor.execute('''
                UPDATE split_progress
                SET progress = ?
                WHERE file_id = ?
            ''', (progress, file_id))
            conn.commit()
        
        # 完成
        cursor.execute('''
            UPDATE split_progress
            SET progress = 100, status = 2, status_name = ?
            WHERE file_id = ?
        ''', ('完成', file_id))
        conn.commit()
        
    except Exception as e:
        # 发生错误
        error_msg = f'拆分失败: {str(e)}'
        cursor.execute('''
            UPDATE split_progress
            SET progress = 0, status = -1, status_name = ?
            WHERE file_id = ?
        ''', (error_msg, file_id))
        conn.commit()
    
    finally:
        conn.close()

def start_split_task(file_id, filepath, filetype):
    """启动异步拆分任务"""
    thread = threading.Thread(
        target=split_document_task,
        args=(file_id, filepath, filetype)
    )
    thread.daemon = True
    thread.start()

