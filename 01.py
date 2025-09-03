import os
import re
from html.parser import HTMLParser

class HTMLTextExtractor(HTMLParser):
    """HTML解析器，用于提取HTML文件中的文本内容"""
    def __init__(self):
        super().__init__()
        self.reset()
        self.strict = False
        self.convert_charrefs = True
        self.text = []
        self.ignore_tags = {'script', 'style', 'head', 'meta', 'link', 'noscript'}
        self.current_ignore_tag = None
    
    def handle_starttag(self, tag, attrs):
        if tag in self.ignore_tags:
            self.current_ignore_tag = tag
    
    def handle_endtag(self, tag):
        if tag == self.current_ignore_tag:
            self.current_ignore_tag = None
        elif tag == 'p' or tag == 'br' or tag == 'div':
            self.text.append('\n')
    
    def handle_data(self, data):
        if not self.current_ignore_tag:
            # 移除多余的空白字符
            cleaned = re.sub(r'\s+', ' ', data.strip())
            if cleaned:
                self.text.append(cleaned)
    
    def get_text(self):
        return '\n'.join(self.text)

def extract_text_from_html(html_content):
    """从HTML内容中提取纯文本"""
    parser = HTMLTextExtractor()
    parser.feed(html_content)
    return parser.get_text()

def process_directory():
    # 获取当前程序所在目录
    base_dir = os.path.dirname(os.path.abspath(__file__))
    # 设置输出文件路径
    output_file = os.path.join(base_dir, "extracted_contents.txt")
    
    # 支持的扩展名及处理函数
    file_processors = {
        '.py': lambda content: content,  # Python文件原样保存
        '.html': extract_text_from_html,  # HTML文件提取文本
        '.txt': lambda content: content,  # TXT文件原样保存
        '.htm': extract_text_from_html   # 支持.htm扩展名
    }
    
    # 收集所有支持的文件
    valid_files = []
    for root, dirs, files in os.walk(base_dir):
        for file in files:
            _, ext = os.path.splitext(file)
            ext = ext.lower()
            if ext in file_processors:
                file_path = os.path.join(root, file)
                # 计算相对于程序目录的相对路径
                rel_path = os.path.relpath(file_path, base_dir)
                valid_files.append((rel_path, ext))
    
    # 按路径排序文件
    valid_files.sort(key=lambda x: x[0])
    
    # 写入输出文件
    with open(output_file, "w", encoding="utf-8") as out_f:
        for i, (file_path, ext) in enumerate(valid_files):
            # 文件路径标记
            out_f.write(f"#{file_path}\n")
            
            try:
                full_path = os.path.join(base_dir, file_path)
                # 读取文件内容
                with open(full_path, "r", encoding="utf-8") as in_f:
                    content = in_f.read()
                
                # 根据文件类型处理内容
                processed_content = file_processors[ext](content)
                out_f.write(processed_content)
                
                # 确保每个文件内容后有换行（最后一个文件除外）
                if i < len(valid_files) - 1 and not processed_content.endswith("\n"):
                    out_f.write("\n")
                    
            except Exception as e:
                out_f.write(f"# 处理文件时出错: {str(e)}\n")
                
            # 文件间添加分隔空行
            if i < len(valid_files) - 1:
                out_f.write("\n\n")

if __name__ == "__main__":
    process_directory()
    print("所有文件内容已提取并保存到 extracted_contents.txt")