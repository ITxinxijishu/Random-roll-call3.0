import os
import json
from datetime import datetime
from django.conf import settings

# 数据存储目录
DATA_DIR = os.path.join(settings.BASE_DIR, 'data')

# 确保数据目录存在
os.makedirs(DATA_DIR, exist_ok=True)

class FileDB:
    @staticmethod
    def _get_file_path(filename):
        """获取文件的完整路径"""
        return os.path.join(DATA_DIR, filename)

    @staticmethod
    def read(filename):
        """从JSON文件中读取数据"""
        file_path = FileDB._get_file_path(filename)
        if not os.path.exists(file_path):
            return []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return []

    @staticmethod
    def write(filename, data):
        """将数据写入JSON文件"""
        file_path = FileDB._get_file_path(filename)
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except IOError:
            return False

    @staticmethod
    def get_by_id(filename, id):
        """根据ID获取数据项"""
        data = FileDB.read(filename)
        for item in data:
            if item.get('id') == id:
                return item
        return None

    @staticmethod
    def get_one(filename, **kwargs):
        """根据条件获取单个数据项"""
        data = FileDB.read(filename)
        for item in data:
            if all(item.get(k) == v for k, v in kwargs.items()):
                return item
        return None

    @staticmethod
    def add(filename, item):
        """添加新数据项"""
        data = FileDB.read(filename)
        # 生成新ID
        max_id = max((item.get('id', 0) for item in data), default=0)
        item['id'] = max_id + 1
        # 添加时间戳
        item['created_at'] = datetime.now().isoformat()
        data.append(item)
        return FileDB.write(filename, data)

    @staticmethod
    def update(filename, id, updated_item):
        """更新数据项"""
        data = FileDB.read(filename)
        for i, item in enumerate(data):
            if item.get('id') == id:
                data[i].update(updated_item)
                data[i]['updated_at'] = datetime.now().isoformat()
                return FileDB.write(filename, data)
        return False

    @staticmethod
    def delete(filename, id):
        """删除数据项"""
        data = FileDB.read(filename)
        new_data = [item for item in data if item.get('id') != id]
        return FileDB.write(filename, new_data)

    @staticmethod
    def filter(filename, **kwargs):
        """根据条件筛选数据"""
        data = FileDB.read(filename)
        return [item for item in data if all(item.get(k) == v for k, v in kwargs.items())]

    @staticmethod
    def all(filename):
        """获取所有数据"""
        return FileDB.read(filename)

# 初始化数据文件
def init_data_files():
    # 初始化班级数据
    if not os.path.exists(FileDB._get_file_path('classes.json')):
        # 从class_teachers.txt导入班级信息
        class_teachers = []
        try:
            with open(os.path.join(settings.BASE_DIR, 'xinxi', 'class_teachers.txt'), 'r', encoding='utf-8') as f:
                for line in f:
                    parts = line.strip().split('|')
                    if len(parts) >= 3:
                        class_name = parts[2]
                        class_teachers.append({'name': class_name})
        except IOError:
            pass

        # 去重并写入班级数据
        unique_classes = []
        seen = set()
        for cls in class_teachers:
            if cls['name'] not in seen:
                seen.add(cls['name'])
                unique_classes.append(cls)

        for i, cls in enumerate(unique_classes):
            cls['id'] = i + 1
            cls['created_at'] = datetime.now().isoformat()

        FileDB.write('classes.json', unique_classes)

    # 初始化其他数据文件
    for filename in ['students.json', 'courses.json', 'schedules.json', 'attendances.json']:
        if not os.path.exists(FileDB._get_file_path(filename)):
            FileDB.write(filename, [])

# 原有函数保持不变

def get_banji_path():
    return os.path.join(settings.BASE_DIR, 'banji.txt')

def get_class_path(class_id):
    return os.path.join(settings.BASE_DIR, f'{class_id}.txt')

def read_all_banji():
    """读取所有班级编号"""
    try:
        with open(get_banji_path(), 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        return []

def save_all_banji(banji_list):
    """保存班级列表"""
    with open(get_banji_path(), 'w', encoding='utf-8') as f:
        f.write('\n'.join(banji_list))

def read_class_students(class_id):
    """读取指定班级的学生"""
    try:
        with open(get_class_path(class_id), 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        return []

def save_class_students(class_id, students):
    """保存班级学生名单"""
    with open(get_class_path(class_id), 'w', encoding='utf-8') as f:
        f.write('\n'.join(students))

def class_exists(class_id):
    """检查班级是否存在"""
    return os.path.exists(get_class_path(class_id))

def user_exists(file_path, username):
    """检查用户名是否已存在"""
    if not os.path.exists(file_path):
        return False
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split('|')
            if len(parts) > 0 and parts[0] == username:
                return True
    return False