import os
import re
from docx import Document
from PyPDF2 import PdfReader
import olefile

class DocumentParser:
    """文档解析器基类"""
    
    def __init__(self, filepath):
        self.filepath = filepath
        self.chapters = []
    
    def parse(self):
        """解析文档，返回章节列表"""
        raise NotImplementedError

class DocxParser(DocumentParser):
    """DOCX文档解析器"""
    
    def parse(self):
        """解析DOCX文档"""
        doc = Document(self.filepath)
        chapters = []
        current_chapter = []
        chapter_stack = []  # 章节层级栈
        sort = 0
        
        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            
            # 检测是否是标题
            style_name = para.style.name if para.style else ''
            
            # 判断标题级别
            level = None
            if 'Heading 1' in style_name or style_name == '标题 1':
                level = 1
            elif 'Heading 2' in style_name or style_name == '标题 2':
                level = 2
            elif 'Heading 3' in style_name or style_name == '标题 3':
                level = 3
            elif 'Heading 4' in style_name or style_name == '标题 4':
                level = 4
            elif 'Heading 5' in style_name or style_name == '标题 5':
                level = 5
            elif 'Heading 6' in style_name or style_name == '标题 6':
                level = 6
            else:
                # 尝试通过格式判断（加粗、字号大等）
                if self._is_chapter_title(text):
                    level = self._guess_chapter_level(text)
            
            if level:
                # 保存之前的章节
                if current_chapter:
                    chapter_text = '\n'.join(current_chapter)
                    if chapter_stack:
                        chapter_name = chapter_stack[-1]['name']
                        chapter_full_name = ' > '.join([c['name'] for c in chapter_stack])
                        chapters.append({
                            'sort': sort,
                            'chapter_name': chapter_name,
                            'chapter_full_name': chapter_full_name,
                            'text': chapter_text
                        })
                        sort += 1
                    current_chapter = []
                
                # 更新章节栈
                while chapter_stack and chapter_stack[-1]['level'] >= level:
                    chapter_stack.pop()
                
                chapter_stack.append({
                    'level': level,
                    'name': text
                })
            else:
                # 普通内容
                current_chapter.append(text)
        
        # 保存最后一个章节
        if current_chapter and chapter_stack:
            chapter_text = '\n'.join(current_chapter)
            chapter_name = chapter_stack[-1]['name']
            chapter_full_name = ' > '.join([c['name'] for c in chapter_stack])
            chapters.append({
                'sort': sort,
                'chapter_name': chapter_name,
                'chapter_full_name': chapter_full_name,
                'text': chapter_text
            })
        
        return chapters
    
    def _is_chapter_title(self, text):
        """判断是否是章节标题"""
        # 常见的章节标题模式
        patterns = [
            r'^第[一二三四五六七八九十百千\d]+[章节部分篇]',
            r'^\d+(\.\d+)*[\s\u3000]*',
            r'^[一二三四五六七八九十]+[\s\u3000]*[、.]',
        ]
        for pattern in patterns:
            if re.match(pattern, text):
                return True
        return False
    
    def _guess_chapter_level(self, text):
        """猜测章节级别"""
        if re.match(r'^第[一二三四五六七八九十百千\d]+[章部篇]', text):
            return 1
        elif re.match(r'^第[一二三四五六七八九十百千\d]+节', text):
            return 2
        elif re.match(r'^\d+[\s\u3000]', text):
            # 统计点号数量
            dots = text.count('.')
            return min(dots + 1, 6)
        elif re.match(r'^[一二三四五六七八九十]+[\s\u3000]*[、.]', text):
            return 2
        return 1

class DocParser(DocumentParser):
    """DOC文档解析器（旧版Word格式）"""
    
    def parse(self):
        """解析DOC文档"""
        # 使用olefile读取doc文件
        try:
            ole = olefile.OleFileIO(self.filepath)
            # 尝试读取WordDocument流
            if ole.exists('WordDocument'):
                # 简单的文本提取（doc格式复杂，这里做简化处理）
                # 实际生产环境建议使用pywin32或antiword等工具
                data = ole.openstream('WordDocument').read()
                # 提取可见文本（简化版）
                text = self._extract_text_from_doc(data)
                
                # 按行分割并识别章节
                lines = text.split('\n')
                chapters = self._parse_lines_to_chapters(lines)
                ole.close()
                return chapters
            ole.close()
        except Exception as e:
            # 如果解析失败，返回整个文档作为一个章节
            return [{
                'sort': 0,
                'chapter_name': '文档内容',
                'chapter_full_name': '文档内容',
                'text': f'DOC文件解析失败，请转换为DOCX格式。错误: {str(e)}'
            }]
        
        return []
    
    def _extract_text_from_doc(self, data):
        """从DOC二进制数据中提取文本（简化版）"""
        # 这是一个非常简化的实现
        # 实际的doc格式解析非常复杂
        text = ''
        try:
            # 尝试解码可打印字符
            for i in range(len(data)):
                if 32 <= data[i] <= 126 or data[i] in [10, 13]:
                    text += chr(data[i])
        except:
            pass
        return text
    
    def _parse_lines_to_chapters(self, lines):
        """将文本行解析为章节"""
        chapters = []
        current_chapter = []
        chapter_stack = []
        sort = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 判断是否是章节标题
            level = None
            if re.match(r'^第[一二三四五六七八九十百千\d]+[章节部分篇]', line):
                level = 1
            elif re.match(r'^\d+(\.\d+)+', line):
                dots = line.split()[0].count('.')
                level = min(dots + 1, 6)
            
            if level:
                # 保存之前的章节
                if current_chapter and chapter_stack:
                    chapter_text = '\n'.join(current_chapter)
                    chapter_name = chapter_stack[-1]['name']
                    chapter_full_name = ' > '.join([c['name'] for c in chapter_stack])
                    chapters.append({
                        'sort': sort,
                        'chapter_name': chapter_name,
                        'chapter_full_name': chapter_full_name,
                        'text': chapter_text
                    })
                    sort += 1
                    current_chapter = []
                
                # 更新章节栈
                while chapter_stack and chapter_stack[-1]['level'] >= level:
                    chapter_stack.pop()
                
                chapter_stack.append({
                    'level': level,
                    'name': line
                })
            else:
                current_chapter.append(line)
        
        # 保存最后一个章节
        if current_chapter and chapter_stack:
            chapter_text = '\n'.join(current_chapter)
            chapter_name = chapter_stack[-1]['name']
            chapter_full_name = ' > '.join([c['name'] for c in chapter_stack])
            chapters.append({
                'sort': sort,
                'chapter_name': chapter_name,
                'chapter_full_name': chapter_full_name,
                'text': chapter_text
            })
        
        return chapters

class PdfParser(DocumentParser):
    """PDF文档解析器"""
    
    def parse(self):
        """解析PDF文档"""
        reader = PdfReader(self.filepath)
        all_text = []
        
        # 提取所有页面的文本
        for page in reader.pages:
            text = page.extract_text()
            if text:
                all_text.append(text)
        
        # 合并所有文本
        full_text = '\n'.join(all_text)
        lines = full_text.split('\n')
        
        # 解析章节
        chapters = []
        current_chapter = []
        chapter_stack = []
        sort = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 判断是否是章节标题
            level = None
            if self._is_chapter_title(line):
                level = self._guess_chapter_level(line)
            
            if level:
                # 保存之前的章节
                if current_chapter and chapter_stack:
                    chapter_text = '\n'.join(current_chapter)
                    chapter_name = chapter_stack[-1]['name']
                    chapter_full_name = ' > '.join([c['name'] for c in chapter_stack])
                    chapters.append({
                        'sort': sort,
                        'chapter_name': chapter_name,
                        'chapter_full_name': chapter_full_name,
                        'text': chapter_text
                    })
                    sort += 1
                    current_chapter = []
                
                # 更新章节栈
                while chapter_stack and chapter_stack[-1]['level'] >= level:
                    chapter_stack.pop()
                
                chapter_stack.append({
                    'level': level,
                    'name': line
                })
            else:
                current_chapter.append(line)
        
        # 保存最后一个章节
        if current_chapter and chapter_stack:
            chapter_text = '\n'.join(current_chapter)
            chapter_name = chapter_stack[-1]['name']
            chapter_full_name = ' > '.join([c['name'] for c in chapter_stack])
            chapters.append({
                'sort': sort,
                'chapter_name': chapter_name,
                'chapter_full_name': chapter_full_name,
                'text': chapter_text
            })
        
        # 如果没有识别到章节，将整个文档作为一个章节
        if not chapters:
            chapters.append({
                'sort': 0,
                'chapter_name': '全文',
                'chapter_full_name': '全文',
                'text': full_text
            })
        
        return chapters
    
    def _is_chapter_title(self, text):
        """判断是否是章节标题"""
        patterns = [
            r'^第[一二三四五六七八九十百千\d]+[章节部分篇]',
            r'^\d+(\.\d+)*[\s\u3000]+[\u4e00-\u9fa5]',
            r'^[一二三四五六七八九十]+[\s\u3000]*[、.]',
        ]
        for pattern in patterns:
            if re.match(pattern, text):
                return True
        return False
    
    def _guess_chapter_level(self, text):
        """猜测章节级别"""
        if re.match(r'^第[一二三四五六七八九十百千\d]+[章部篇]', text):
            return 1
        elif re.match(r'^第[一二三四五六七八九十百千\d]+节', text):
            return 2
        elif re.match(r'^\d+[\s\u3000]', text):
            dots = text.split()[0].count('.')
            return min(dots + 1, 6)
        elif re.match(r'^[一二三四五六七八九十]+[\s\u3000]*[、.]', text):
            return 2
        return 1

def get_parser(filepath, filetype):
    """根据文件类型获取解析器"""
    if filetype == 'docx':
        return DocxParser(filepath)
    elif filetype == 'doc':
        return DocParser(filepath)
    elif filetype == 'pdf':
        return PdfParser(filepath)
    else:
        raise ValueError(f'不支持的文件类型: {filetype}')

