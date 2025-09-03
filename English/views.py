import random
import os
from django.shortcuts import render
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from call.models import Attendance
from datetime import datetime, time

# 获取当前应该使用的重置时间点
def get_current_reset_time():
    time_path = os.path.join(settings.BASE_DIR, 'time.txt')
    try:
        with open(time_path, 'r', encoding='utf-8') as f:
            times = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        return None
    reset_times = []
    for t in times:
        try:
            hour, minute = map(int, t.split(':'))
            reset_times.append(time(hour, minute))
        except ValueError:
            continue
    if not reset_times:
        return None
    reset_times.sort()
    now = datetime.now().time()
    current_reset_time = None
    for rt in reset_times:
        if rt <= now:
            current_reset_time = rt
        else:
            break
    if current_reset_time is None:
        current_reset_time = reset_times[-1]
    return current_reset_time

# 英语单词随机点名功能
def english_random_word(request):
    # 读取单词文件并按单元分组
    word_units = {}
    current_unit = "默认单元"
    try:
        with open('static/English/list.txt', 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.isspace():
                    # 检查是否是单元行
                    if ('unit' in line.lower() or '单元' in line) and ('年级' in line or '（' in line):
                        current_unit = line
                        if current_unit not in word_units:
                            word_units[current_unit] = []
                    else:
                        # 确保当前单元存在
                        if current_unit not in word_units:
                            word_units[current_unit] = []
                        # 添加单词到当前单元
                        word_units[current_unit].append(line)
    except Exception as e:
        print(f"读取单词文件错误: {e}")
        # 如果文件格式不符合预期或读取失败，使用简单模式
        word_units = {"默认单元": ["apple-apple"]}
    
    # 获取所有单元名称
    units = list(word_units.keys())
    
    selected_word = None
    selected_word_chinese = None
    selected_word_english = None
    selected_unit = None
    audio_exists = False
    
    # 读取班级列表用于模板显示
    classes = []
    banji_path = os.path.join(settings.BASE_DIR, 'banji.txt')
    try:
        with open(banji_path, 'r', encoding='utf-8') as f:
            classes = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        pass
    
    if request.method == 'POST':
        # 处理一键双随机请求
        if request.POST.get('action') == 'both_random':
            selected_class = request.POST.get('class_num')
            selected_unit_values = request.POST.getlist('selected_units')
              
            # 处理随机点名
            if selected_class:
                request.session['last_selected_class'] = selected_class
                current_reset_time = get_current_reset_time()
                last_reset = cache.get(f'{selected_class}_last_reset')
                need_initialize = last_reset != current_reset_time
                  
                try:
                    if need_initialize:
                        file_path = os.path.join(settings.BASE_DIR, f'{selected_class}.txt')
                        with open(file_path, 'r', encoding='utf-8') as f:
                            students = [line.strip() for line in f if line.strip()]
                        random.shuffle(students)
                        cache.set(f'{selected_class}_remaining', students.copy(), None)
                        cache.set(f'{selected_class}_called', [], None)
                        cache.set(f'{selected_class}_last_reset', current_reset_time, None)
                    else:
                        remaining = cache.get(f'{selected_class}_remaining')
                        if not remaining:
                            file_path = os.path.join(settings.BASE_DIR, f'{selected_class}.txt')
                            with open(file_path, 'r', encoding='utf-8') as f:
                                students = [line.strip() for line in f if line.strip()]
                            random.shuffle(students)
                            cache.set(f'{selected_class}_remaining', students.copy(), None)
                            cache.set(f'{selected_class}_called', [], None)
                      
                    remaining = cache.get(f'{selected_class}_remaining')
                    called = cache.get(f'{selected_class}_called')
                      
                    if remaining:
                        selected_student = remaining.pop(0)
                        called.append(selected_student)
                        cache.set(f'{selected_class}_remaining', remaining, None)
                        cache.set(f'{selected_class}_called', called, None)
                          
                        # 创建并保存考勤记录
                        attendance = Attendance(
                            student_name=selected_student,
                            class_name=selected_class,
                            timestamp=timezone.now().isoformat()
                        )
                        attendance.save()
                        request.session['last_selected_student'] = selected_student
                    else:
                        # 所有学生都已点名，重新开始
                        file_path = os.path.join(settings.BASE_DIR, f'{selected_class}.txt')
                        with open(file_path, 'r', encoding='utf-8') as f:
                            students = [line.strip() for line in f if line.strip()]
                        random.shuffle(students)
                        cache.set(f'{selected_class}_remaining', students[1:], None)  # 去掉第一个元素
                        cache.set(f'{selected_class}_called', [students[0]], None)  # 设置第一个元素为已调用
                        selected_student = students[0]
                          
                        # 创建并保存考勤记录
                        attendance = Attendance(
                            student_name=selected_student,
                            class_name=selected_class,
                            timestamp=timezone.now().isoformat()
                        )
                        attendance.save()
                        request.session['last_selected_student'] = selected_student
                except FileNotFoundError:
                    selected_student = "班级文件不存在"
                    attendance = Attendance(
                        student_name="错误：班级文件不存在",
                        class_name=selected_class,
                        timestamp=timezone.now().isoformat()
                    )
                    attendance.save()
            
            # 处理随机单词
            # 如果没有选择单元，则使用所有单元
            if not selected_unit_values:
                selected_unit_values = units
            
            # 创建一个包含所有选中单元单词的列表
            all_selected_words = []
            for unit in selected_unit_values:
                if unit in word_units:
                    for word in word_units[unit]:
                        # 处理苹果-apple格式的单词
                        if '-' in word:
                            parts = word.split('-', 1)
                            if len(parts) == 2:
                                # 保存中文和英文的组合（注意顺序：中文在前，英文在后）
                                all_selected_words.append((parts[0], parts[1], unit))
            
            # 随机选择一个单词
            if all_selected_words:
                selected_word_chinese, selected_word_english, selected_unit = random.choice(all_selected_words)
                selected_word = selected_word_chinese  # 初始显示中文
                
                # 检查音频文件是否存在
                audio_path = os.path.join('static', 'English', f'{selected_word_english.lower()}.mp3')
                audio_exists = os.path.isfile(audio_path)
                
                # 保存英文单词到session，用于前端点击后显示
                request.session['selected_word_english'] = selected_word_english
            
            # 直接返回结果，不执行后续逻辑
            context = {
                'title': '英语单词与随机点名系统',
                'units': units,
                'classes': classes,
                'selected_word': selected_word,
                'selected_word_chinese': selected_word_chinese,
                'selected_word_english': None,  # 初始不显示英文
                'selected_unit': selected_unit,
                'audio_exists': audio_exists,
                'selected_student': selected_student,
                'selected_class': selected_class
            }
            return render(request, 'english_random_word.html', context)
        
        # 处理随机点名请求
        if request.POST.get('action') == 'roll_call':
            selected_class = request.POST.get('class_num')
            if selected_class:
                request.session['last_selected_class'] = selected_class
                current_reset_time = get_current_reset_time()
                last_reset = cache.get(f'{selected_class}_last_reset')
                need_initialize = last_reset != current_reset_time
                  
                try:
                    if need_initialize:
                        file_path = os.path.join(settings.BASE_DIR, f'{selected_class}.txt')
                        with open(file_path, 'r', encoding='utf-8') as f:
                            students = [line.strip() for line in f if line.strip()]
                        random.shuffle(students)
                        cache.set(f'{selected_class}_remaining', students.copy(), None)
                        cache.set(f'{selected_class}_called', [], None)
                        cache.set(f'{selected_class}_last_reset', current_reset_time, None)
                    else:
                        remaining = cache.get(f'{selected_class}_remaining')
                        if not remaining:
                            file_path = os.path.join(settings.BASE_DIR, f'{selected_class}.txt')
                            with open(file_path, 'r', encoding='utf-8') as f:
                                students = [line.strip() for line in f if line.strip()]
                            random.shuffle(students)
                            cache.set(f'{selected_class}_remaining', students.copy(), None)
                            cache.set(f'{selected_class}_called', [], None)
                      
                    remaining = cache.get(f'{selected_class}_remaining')
                    called = cache.get(f'{selected_class}_called')
                      
                    if remaining:
                        selected_student = remaining.pop(0)
                        called.append(selected_student)
                        cache.set(f'{selected_class}_remaining', remaining, None)
                        cache.set(f'{selected_class}_called', called, None)
                          
                        # 创建并保存考勤记录
                        attendance = Attendance(
                            student_name=selected_student,
                            class_name=selected_class,
                            timestamp=timezone.now().isoformat()
                        )
                        attendance.save()
                        request.session['last_selected_student'] = selected_student
                        
                        context = {
                            'title': '英语单词与随机点名系统',
                            'units': units,
                            'classes': classes,
                            'selected_student': selected_student,
                            'selected_class': selected_class,
                            'selected_word': selected_word,
                            'selected_word_chinese': selected_word_chinese,
                            'selected_word_english': selected_word_english,
                            'selected_unit': selected_unit,
                            'audio_exists': audio_exists
                        }
                        return render(request, 'english_random_word.html', context)
                except FileNotFoundError:
                    selected_student = "班级文件不存在"
                    attendance = Attendance(
                        student_name="错误：班级文件不存在",
                        class_name=selected_class,
                        timestamp=timezone.now().isoformat()
                    )
                    attendance.save()
                    request.session['last_selected_student'] = selected_student
        
        # 处理随机单词请求
        elif 'action' not in request.POST or request.POST['action'] == 'random_word':
            # 获取选中的单元
            selected_unit_values = request.POST.getlist('selected_units')
            
            # 如果没有选择单元，则使用所有单元
            if not selected_unit_values:
                selected_unit_values = units
            
            # 处理随机单词
            # 创建一个包含所有选中单元单词的列表
            all_selected_words = []
            for unit in selected_unit_values:
                if unit in word_units:
                    for word in word_units[unit]:
                        # 处理苹果-apple格式的单词
                        if '-' in word:
                            parts = word.split('-', 1)
                            if len(parts) == 2:
                                # 保存中文和英文的组合（注意顺序：中文在前，英文在后）
                                all_selected_words.append((parts[0], parts[1], unit))
            
            # 随机选择一个单词
            if all_selected_words:
                selected_word_chinese, selected_word_english, selected_unit = random.choice(all_selected_words)
                selected_word = selected_word_chinese  # 初始显示中文
                
                # 检查音频文件是否存在
                audio_path = os.path.join('static', 'English', f'{selected_word_english.lower()}.mp3')
                audio_exists = os.path.isfile(audio_path)
                
                # 保存英文单词到session，用于前端点击后显示
                request.session['selected_word_english'] = selected_word_english
    
    # 从session获取上次选中的学生信息
    selected_student = request.session.get('last_selected_student')
    selected_class = request.session.get('last_selected_class')
    
    context = {
        'title': '英语单词与随机点名系统',
        'units': units,
        'classes': classes,
        'selected_word': selected_word,
        'selected_word_chinese': selected_word_chinese,
        'selected_word_english': selected_word_english,
        'selected_unit': selected_unit,
        'audio_exists': audio_exists,
        'selected_student': selected_student,
        'selected_class': selected_class
    }
    
    return render(request, 'english_random_word.html', context)

# 学生随机点名功能
def student_roll_call(request):
    user = request.session.get('user', None)
    banji_path = os.path.join(settings.BASE_DIR, 'banji.txt')
    
    # 读取班级列表
    try:
        with open(banji_path, 'r', encoding='utf-8') as f:
            classes = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        classes = []
    
    selected_student = None
    selected_class = None
    current_reset_time = get_current_reset_time()
    last_selected_class = request.session.get('last_selected_class')
    last_selected_student = request.session.get('last_selected_student')
    
    if request.method == 'POST':
        selected_class = request.POST.get('class_num')
        if selected_class:
            request.session['last_selected_class'] = selected_class
            last_reset = cache.get(f'{selected_class}_last_reset')
            need_initialize = last_reset != current_reset_time
             
            try:
                if need_initialize:
                    file_path = os.path.join(settings.BASE_DIR, f'{selected_class}.txt')
                    with open(file_path, 'r', encoding='utf-8') as f:
                        students = [line.strip() for line in f if line.strip()]
                    random.shuffle(students)
                    cache.set(f'{selected_class}_remaining', students.copy(), None)
                    cache.set(f'{selected_class}_called', [], None)
                    cache.set(f'{selected_class}_last_reset', current_reset_time, None)
                else:
                    remaining = cache.get(f'{selected_class}_remaining')
                    if not remaining:
                        file_path = os.path.join(settings.BASE_DIR, f'{selected_class}.txt')
                        with open(file_path, 'r', encoding='utf-8') as f:
                            students = [line.strip() for line in f if line.strip()]
                        random.shuffle(students)
                        cache.set(f'{selected_class}_remaining', students.copy(), None)
                        cache.set(f'{selected_class}_called', [], None)
                 
                remaining = cache.get(f'{selected_class}_remaining')
                called = cache.get(f'{selected_class}_called')
                 
                if remaining:
                    selected_student = remaining.pop(0)
                    called.append(selected_student)
                    cache.set(f'{selected_class}_remaining', remaining, None)
                    cache.set(f'{selected_class}_called', called, None)
                     
                    # 创建并保存考勤记录
                    attendance = Attendance(
                        student_name=selected_student,
                        class_name=selected_class,
                        timestamp=timezone.now().isoformat()
                    )
                    attendance.save()
                else:
                    # 所有学生都已点名，重新开始
                    file_path = os.path.join(settings.BASE_DIR, f'{selected_class}.txt')
                    with open(file_path, 'r', encoding='utf-8') as f:
                        students = [line.strip() for line in f if line.strip()]
                    random.shuffle(students)
                    cache.set(f'{selected_class}_remaining', students[1:], None)  # 去掉第一个元素
                    cache.set(f'{selected_class}_called', [students[0]], None)  # 设置第一个元素为已调用
                    selected_student = students[0]
                     
                    # 创建并保存考勤记录
                    attendance = Attendance(
                        student_name=selected_student,
                        class_name=selected_class,
                        timestamp=timezone.now().isoformat()
                    )
                    attendance.save()
                 
                request.session['last_selected_student'] = selected_student
            except FileNotFoundError:
                selected_student = "班级文件不存在"
                attendance = Attendance(
                    student_name="错误：班级文件不存在",
                    class_name=selected_class,
                    timestamp=timezone.now().isoformat()
                )
                attendance.save()
    else:
        selected_class = last_selected_class
        selected_student = last_selected_student
    
    # 获取考勤统计数据
    all_attendance = Attendance.all()
    
    # 最近7天的考勤记录统计
    date_counts = {}
    for record in all_attendance:
        date = record.timestamp.split('T')[0]
        date_counts[date] = date_counts.get(date, 0) + 1
    recent_attendance = sorted([{'timestamp__date': k, 'date_count': v} for k, v in date_counts.items()], 
                              key=lambda x: x['timestamp__date'], reverse=True)[:7]
    
    # 班级考勤总数统计
    class_counts = {}
    for record in all_attendance:
        class_name = record.class_name
        class_counts[class_name] = class_counts.get(class_name, 0) + 1
    class_totals = sorted([{'class_name': k, 'total': v} for k, v in class_counts.items()],
                         key=lambda x: x['total'], reverse=True)
    
    # 读取单词单元列表用于模板显示
    word_units = {}
    current_unit = "默认单元"
    try:
        with open('static/English/list.txt', 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.isspace():
                    if ('unit' in line.lower() or '单元' in line) and ('年级' in line or '（' in line):
                        current_unit = line
                        if current_unit not in word_units:
                            word_units[current_unit] = []
    except Exception as e:
        print(f"读取单词文件错误: {e}")
    units = list(word_units.keys())
    
    return render(request, 'english_random_word.html', {
        'classes': classes,
        'units': units,
        'selected_student': selected_student,
        'selected_class': selected_class,
        'current_reset_time': current_reset_time,
        'recent_attendance': recent_attendance,
        'class_totals': class_totals,
        'user': user
    })
