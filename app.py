from flask import Flask, request, jsonify
import os
from werkzeug.utils import secure_filename
from utils.snowflake import SnowflakeIDGenerator
from database.db import init_db, get_db_connection
from tasks.split_task import start_split_task
import time

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'files'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB

# 确保上传目录存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('db', exist_ok=True)

# 初始化数据库
init_db()

# 初始化雪花ID生成器
id_generator = SnowflakeIDGenerator(worker_id=1, datacenter_id=1)

ALLOWED_EXTENSIONS = {'doc', 'docx', 'pdf'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/upload', methods=['POST'])
def upload_file():
    """上传文件接口"""
    if 'file' not in request.files:
        return jsonify({'error': '没有文件'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '文件名为空'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': '不支持的文件格式，仅支持doc、docx、pdf'}), 400
    
    # 生成雪花ID
    file_id = id_generator.generate_id()
    
    # 获取文件扩展名
    original_filename = secure_filename(file.filename)
    file_ext = original_filename.rsplit('.', 1)[1].lower()
    
    # 保存文件
    saved_filename = f"{file_id}.{file_ext}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], saved_filename)
    file.save(filepath)
    
    # 获取文件大小
    file_size = os.path.getsize(filepath)
    
    # 保存文件信息到数据库
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO file_info (id, filename, filetype, size)
        VALUES (?, ?, ?, ?)
    ''', (file_id, original_filename, file_ext, file_size))
    
    # 初始化拆分进度
    cursor.execute('''
        INSERT INTO split_progress (file_id, progress, status, status_name)
        VALUES (?, ?, ?, ?)
    ''', (file_id, 0, 0, '等待拆分'))
    
    conn.commit()
    
    # 获取文件信息返回
    cursor.execute('SELECT id, filename, filetype, size FROM file_info WHERE id = ?', (file_id,))
    row = cursor.fetchone()
    conn.close()
    
    file_info = {
        'id': row[0],
        'filename': row[1],
        'filetype': row[2],
        'size': row[3]
    }
    
    # 异步启动拆分任务
    start_split_task(file_id, filepath, file_ext)
    
    return jsonify(file_info), 200

@app.route('/query/<int:file_id>', methods=['GET'])
def query_progress(file_id):
    """查询文件拆分进度和内容"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 查询进度
    cursor.execute('''
        SELECT progress, status, status_name
        FROM split_progress
        WHERE file_id = ?
    ''', (file_id,))
    
    progress_row = cursor.fetchone()
    
    if not progress_row:
        conn.close()
        return jsonify({'error': '文件不存在'}), 404
    
    progress = progress_row[0]
    status = progress_row[1]
    status_name = progress_row[2]
    
    result = {
        'file_id': file_id,
        'progress': progress,
        'status': status,
        'status_name': status_name
    }
    
    # 如果未完成，返回进度信息
    if progress < 100:
        conn.close()
        return jsonify(result), 200
    
    # 如果完成，返回内容列表
    cursor.execute('''
        SELECT sort, chapter_name, chapter_full_name, text
        FROM file_content
        WHERE file_id = ?
        ORDER BY sort
    ''', (file_id,))
    
    content_rows = cursor.fetchall()
    conn.close()
    
    contents = []
    for row in content_rows:
        contents.append({
            'sort': row[0],
            'chapter_name': row[1],
            'chapter_full_name': row[2],
            'text': row[3]
        })
    
    result['contents'] = contents
    
    return jsonify(result), 200

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000)

