import os
import sys
import django

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'roll_call.settings')
django.setup()

# 导入并运行初始化函数
from call.file_utils import init_data_files
init_data_files()

print('数据初始化完成!')