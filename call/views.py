import os
import random
import datetime
from datetime import time
from django.shortcuts import render, redirect
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from django.http import JsonResponse
from django.contrib import messages
from functools import wraps
import hashlib
from .file_utils import *
import uuid
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from .models import Attendance, Class, Student, Course, Schedule
from openai import OpenAI
import logging

def manage_banji(request):
    if request.method == 'POST':
        if 'add_banji' in request.POST:
            new_id = request.POST.get('new_id')
            if new_id:
                banji_list = read_all_banji()
                if new_id not in banji_list:
                    banji_list.append(new_id)
                    save_all_banji(banji_list)
                    open(get_class_path(new_id), 'w').close()
        elif 'delete_banji' in request.POST:
            del_id = request.POST.get('delete_banji')
            banji_list = read_all_banji()
            if del_id in banji_list:
                banji_list.remove(del_id)
                save_all_banji(banji_list)
                if class_exists(del_id):
                    os.remove(get_class_path(del_id))
        return redirect('manage_banji')
    banji_list = sorted(read_all_banji(), key=lambda x: int(x))
    return render(request, 'banji.html', {'banji_list': banji_list})
def manage_students(request, class_id):
    if not class_exists(class_id):
        return redirect('manage_banji')
    students = read_class_students(class_id)
    if request.method == 'POST':
        if 'add_students' in request.POST:
            new_names = request.POST.get('new_names', '').strip()
            if new_names:
                name_list = [name.strip() for name in new_names.split('\n') if name.strip()]
                for name in name_list:
                    if name not in students:
                        students.append(name)
                save_class_students(class_id, students)
        elif 'add_student' in request.POST:
            new_name = request.POST.get('new_name')
            if new_name and new_name not in students:
                students.append(new_name)
                save_class_students(class_id, students)
        elif 'delete_student' in request.POST:
            del_name = request.POST.get('delete_student')
            if del_name in students:
                students.remove(del_name)
                save_class_students(class_id, students)
        elif 'edit_student' in request.POST:
            old_name = request.POST.get('old_name')
            new_name = request.POST.get('new_name')
            if old_name in students and new_name:
                index = students.index(old_name)
                students[index] = new_name
                save_class_students(class_id, students)
        return redirect('manage_students', class_id=class_id)
    return render(request, 'students.html', {
        'class_id': class_id,
        'students': students
    })
def get_current_reset_time():
    import datetime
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
            reset_times.append(datetime.time(hour, minute))
        except ValueError:
            continue
    if not reset_times:
        return None
    reset_times.sort()
    now = datetime.datetime.now().time()
    current_reset_time = None
    for rt in reset_times:
        if rt <= now:
            current_reset_time = rt
        else:
            break
    if current_reset_time is None:
        current_reset_time = reset_times[-1]
    return current_reset_time
def index(request):
    user = request.session.get('user', None)
    banji_path = os.path.join(settings.BASE_DIR, 'banji.txt')
    with open(banji_path, 'r', encoding='utf-8') as f:
        classes = [line.strip() for line in f if line.strip()]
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
                    # 修改这里：将Attendance.objects.create()替换为直接创建对象并保存
                    attendance = Attendance(
                        student_name=selected_student,
                        class_name=selected_class,
                        timestamp=timezone.now().isoformat()
                    )
                    attendance.save()
                else:
                    selected_student = "所有学生都已点名"
                    # 修改这里：统一使用isoformat()
                    attendance = Attendance(
                        student_name="点名完成",
                        class_name=selected_class,
                        timestamp=timezone.now().isoformat()  # 添加isoformat()
                    )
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
    
    # Replace ORM queries with manual counting
    all_attendance = Attendance.all()
    
    # Recent attendance by date (last 7 days)
    date_counts = {}
    for record in all_attendance:
        date = record.timestamp.split('T')[0]  # Use dot notation instead of ["]
        date_counts[date] = date_counts.get(date, 0) + 1
    recent_attendance = sorted([{'timestamp__date': k, 'date_count': v} for k, v in date_counts.items()], 
                              key=lambda x: x['timestamp__date'], reverse=True)[:7]
    
    # Class totals
    class_counts = {}
    for record in all_attendance:
        class_name = record.class_name  # Use dot notation instead of ["]
        class_counts[class_name] = class_counts.get(class_name, 0) + 1
    class_totals = sorted([{'class_name': k, 'total': v} for k, v in class_counts.items()],
                         key=lambda x: x['total'], reverse=True)
    
    return render(request, 'index.html', {
        'classes': classes,
        'selected_student': selected_student,
        'selected_class': selected_class,
        'current_reset_time': current_reset_time,
        'recent_attendance': recent_attendance,
        'class_totals': class_totals,
        'user': user
    })
def attendance_statistics(request):
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    banji_path = os.path.join(BASE_DIR, 'banji.txt')
    classes = []
    if os.path.exists(banji_path):
        with open(banji_path, 'r', encoding='utf-8') as f:
            classes = [line.strip() for line in f if line.strip()]
    
    # 手动读取所有考勤记录
    all_attendances = Attendance.all()
    
    # 按班级统计
    class_stats = {}
    for att in all_attendances:
        class_name = att.class_name
        if class_name not in class_stats:
            class_stats[class_name] = {'total_attendances': 0, 'last_time': att.timestamp}
        class_stats[class_name]['total_attendances'] += 1
        if att.timestamp > class_stats[class_name]['last_time']:
            class_stats[class_name]['last_time'] = att.timestamp
    class_stats = sorted(class_stats.items(), key=lambda x: x[1]['total_attendances'], reverse=True)
    class_stats = [{'class_name': k, 'total_attendances': v['total_attendances'], 'last_time': v['last_time']} for k, v in class_stats]
    
    # 按日期统计
    date_stats = {}
    for att in all_attendances:
        date = datetime.fromisoformat(att.timestamp).date()  # Fixed line
        if date not in date_stats:
            date_stats[date] = {'total_attendances': 0, 'last_time': att.timestamp}
        date_stats[date]['total_attendances'] += 1
        if att.timestamp > date_stats[date]['last_time']:
            date_stats[date]['last_time'] = att.timestamp
    date_stats = sorted(date_stats.items(), key=lambda x: x[0], reverse=True)
    date_stats = [{'timestamp__date': k, 'total_attendances': v['total_attendances'], 'last_time': v['last_time']} for k, v in date_stats]
    
    # 按学生统计
    student_stats = {}
    class_total = {}
    for att in all_attendances:
        # 班级总数统计
        if att.class_name not in class_total:
            class_total[att.class_name] = 0
        class_total[att.class_name] += 1
        
        # 学生统计
        key = (att.class_name, att.student_name)
        if key not in student_stats:
            student_stats[key] = {'total_attendances': 0, 'last_time': att.timestamp}
            student_stats[key]['total_attendances'] += 1
        if att.timestamp > student_stats[key]['last_time']:
            student_stats[key]['last_time'] = att.timestamp
    student_stats = sorted(student_stats.items(), key=lambda x: (x[0][0], x[0][1]))
    student_stats = [{
        'class_name': k[0], 
        'student_name': k[1], 
        'total_attendances': v['total_attendances'],
        'class_total': class_total[k[0]],
        'last_time': v['last_time']
    } for k, v in student_stats]
    
    # 按班级-学生统计
    class_student_stats = {}
    for att in all_attendances:
        key = (att.class_name, att.student_name)
        if key not in class_student_stats:
            class_student_stats[key] = {'total_attendances': 0, 'last_time': att.timestamp}
        class_student_stats[key]['total_attendances'] += 1
        if att.timestamp > class_student_stats[key]['last_time']:
            class_student_stats[key]['last_time'] = att.timestamp
    class_student_stats = sorted(class_student_stats.items(), key=lambda x: x[1]['total_attendances'], reverse=True)
    class_student_stats = [{
        'class_name': k[0], 
        'student_name': k[1], 
        'total_attendances': v['total_attendances'], 
        'last_time': v['last_time']
    } for k, v in class_student_stats]
    
    # 按日期-学生统计
    date_student_stats = {}
    for att in all_attendances:
        date = datetime.fromisoformat(att.timestamp).date()  # Fixed line
        key = (date, att.student_name)
        if key not in date_student_stats:
            date_student_stats[key] = {'total_attendances': 0, 'last_time': att.timestamp}
        date_student_stats[key]['total_attendances'] += 1
        if att.timestamp > date_student_stats[key]['last_time']:
            date_student_stats[key]['last_time'] = att.timestamp
    date_student_stats = sorted(date_student_stats.items(), key=lambda x: x[1]['total_attendances'], reverse=True)
    date_student_stats = [{
        'timestamp__date': k[0], 
        'student_name': k[1], 
        'total_attendances': v['total_attendances'], 
        'last_time': v['last_time']
    } for k, v in date_student_stats]
    
    # 按班级-日期统计
    class_date_stats = {}
    for att in all_attendances:
        date = datetime.fromisoformat(att.timestamp).date()  # Fixed line
        key = (att.class_name, date)
        if key not in class_date_stats:
            class_date_stats[key] = {'total_attendances': 0, 'last_time': att.timestamp}
        class_date_stats[key]['total_attendances'] += 1
        if att.timestamp > class_date_stats[key]['last_time']:
            class_date_stats[key]['last_time'] = att.timestamp
    class_date_stats = sorted(class_date_stats.items(), key=lambda x: x[1]['total_attendances'], reverse=True)
    class_date_stats = [{
        'class_name': k[0], 
        'timestamp__date': k[1], 
        'total_attendances': v['total_attendances'], 
        'last_time': v['last_time']
    } for k, v in class_date_stats]
    
    total_attendances = len(all_attendances)
    context = {
        'classes': classes,
        'class_stats': class_stats,
        'date_stats': date_stats,
        'student_stats': student_stats,
        'class_student_stats': class_student_stats,
        'date_student_stats': date_student_stats,
        'class_date_stats': class_date_stats,
        'stat': {
            'total_attendances': total_attendances or 1
        }
    }
    return render(request, 'attendance/statistics.html', context)
def logout_view(request):
    request.session.flush()
    return redirect('login')
def login_view(request):
    if request.method == 'POST':
        is_api = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        user_type = request.POST.get('user_type')
        username = request.POST.get('username')
        password = request.POST.get('password')
        if not all([user_type, username, password]):
            messages.error(request, '所有必填字段都必须填写')
            return redirect('login')
        if user_type == 'student':
            school = request.POST.get('school')
            class_id = request.POST.get('class_id')
            if not all([school, class_id]):
                messages.error(request, '所有必填字段都必须填写')
                return redirect('login')
            school_dir = os.path.join(settings.BASE_DIR, 'xinxi', school)
            if not os.path.exists(school_dir):
                messages.error(request, '学校不存在')
                return redirect('login')
            class_file = os.path.join(school_dir, f'{class_id}.txt')
            if not os.path.exists(class_file):
                messages.error(request, '班级不存在')
                return redirect('login')
            with open(class_file, 'r', encoding='utf-8') as f:
                students = [line.strip() for line in f if line.strip()]
                if username not in students:
                    messages.error(request, '学生姓名不存在')
                    return redirect('login')
            student_info = None
            with open(class_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    if '|' in line:
                        name, pwd = line.split('|', 1)
                        if name == username:
                            student_info = {'name': name, 'password': pwd}
                            break
                    elif line == username:
                        student_info = {'name': username, 'password': '123456', 'first_login': True}
                        break
            if not student_info:
                messages.error(request, '学生姓名不存在')
                return redirect('login')
            if student_info.get('first_login', False):
                if password != '123456':
                    messages.error(request, '密码错误')
                    return redirect('login')
            else:
                if hashlib.md5(password.encode()).hexdigest() != student_info['password']:
                    messages.error(request, '密码错误')
                    return redirect('login')
            request.session['user'] = {'type': 'student', 'name': username, 'school': school, 'class': class_id, 'first_login': True}
            return redirect('change_password')
        elif user_type == 'class_teacher':
            school = request.POST.get('school')
            class_id = request.POST.get('class_id')
            if not all([school, class_id]):
                messages.error(request, '所有必填字段都必须填写')
                return redirect('login')
            return authenticate_user(request, 'class_teachers.txt', username, password, school, class_id)
        elif user_type == 'teacher':
            school = request.POST.get('school')
            if not school:
                messages.error(request, '所有必填字段都必须填写')
                return redirect('login')
            return authenticate_user(request, 'teachers.txt', username, password, school)
        elif user_type == 'education_administrator':
            school = request.POST.get('school')
            if not school:
                messages.error(request, '所有必填字段都必须填写')
                return redirect('login')
            return authenticate_user(request, 'education_administrators.txt', username, password, school)
    school_dir = os.path.join(settings.BASE_DIR, 'xinxi')
    schools = []
    if os.path.exists(school_dir) and os.path.isdir(school_dir):
        schools = [d for d in os.listdir(school_dir) if os.path.isdir(os.path.join(school_dir, d))]
        schools.sort()
    return render(request, 'login.html', {'schools': schools})
@csrf_exempt
def get_classes(request):
    school = request.GET.get('school')
    if not school:
        return JsonResponse({'classes': []})
    school_path = os.path.join(settings.BASE_DIR, 'xinxi', school)
    classes = []
    if os.path.exists(school_path) and os.path.isdir(school_path):
        for file in os.listdir(school_path):
            if file.endswith('.txt'):
                class_id = os.path.splitext(file)[0]
                classes.append(class_id)
        classes.sort()
    return JsonResponse({'classes': classes})
@csrf_protect
def register(request):
    subjects = ['语文', '数学', '英语', '物理', '化学', '生物', '历史', '地理', '政治', '音乐', '体育', '美术', '信息技术']
    schools = []
    school_dir = os.path.join(settings.BASE_DIR, 'xinxi')
    if os.path.exists(school_dir) and os.path.isdir(school_dir):
        schools = [d for d in os.listdir(school_dir) if os.path.isdir(os.path.join(school_dir, d))]
        schools.sort()
    if request.method == 'POST':
        try:
            user_type = request.POST.get('user_type')
            username = request.POST.get('username')
            password = request.POST.get('password')
            school = request.POST.get('school')
            class_id = request.POST.get('class_id')
            subjects = request.POST.getlist('subjects')
            if not all([user_type, username, password, school]):
                messages.error(request, '所有必填字段都必须填写')
                return render(request, 'register.html', {'subjects': subjects, 'schools': schools})
            hashed_pw = hashlib.md5(password.encode()).hexdigest()
            file_map = {
                'class_teacher': 'class_teachers.txt',
                'teacher': 'teachers.txt',
                'education_admin': 'education_administrators.txt'
            }
            if user_type not in file_map:
                messages.error(request, '不支持的用户类型')
                return render(request, 'register.html', {'subjects': subjects, 'schools': schools})
            file_path = os.path.join(settings.BASE_DIR, 'xinxi', file_map[user_type])
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            if user_exists(file_path, username):
                messages.error(request, '用户名已存在')
                return render(request, 'register.html', {'subjects': subjects, 'schools': schools})
            with open(file_path, 'a', encoding='utf-8') as f:
                if user_type == 'class_teacher':
                    f.write(f'{username}|{hashed_pw}|{school}|{class_id}|{",".join(subjects)}\n')
                elif user_type == 'teacher':
                    f.write(f'{username}|{hashed_pw}|{school}|{",".join(subjects)}\n')
                else:
                    f.write(f'{username}|{hashed_pw}|{school}\n')
            messages.success(request, '注册成功，请登录')
            return redirect('login')
        except Exception as e:
            logger = logging.getLogger(__name__)
            logger.error(f"注册失败: {str(e)}", exc_info=True)
            messages.error(request, '注册过程中发生错误，请稍后再试')
            return render(request, 'register.html', {'subjects': subjects, 'schools': schools})
    return render(request, 'register.html', {'subjects': subjects, 'schools': schools})
def authenticate_user(request, filename, username, password, school, class_id=None):
    file_path = os.path.join(settings.BASE_DIR, 'xinxi', filename)
    if not os.path.exists(file_path):
        messages.error(request, '用户数据文件不存在')
        return redirect('login')
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split('|')
            if len(parts) < 3:
                continue
            password_matched = (parts[1] == password) or (parts[1] == hashlib.md5(password.encode()).hexdigest())
            if parts[0] == username and password_matched and parts[2] == school:
                if 'class_teachers' in filename:
                    if class_id and len(parts) > 3 and parts[3] != class_id:
                        continue
                user_type_map = {
                    'class_teachers': 'class_teacher',
                    'teachers': 'teacher',
                    'education_administrators': 'education_administrator'
                }
                user_type = next((ut for key, ut in user_type_map.items() if key in filename), 'unknown')
                request.session['user'] = {
                    'type': user_type,
                    'username': username,
                    'school': school,
                    'class': class_id if user_type == 'class_teacher' else None,
                    'first_login': False
                }
                return redirect('index')
    messages.error(request, '用户名或密码错误')
    return redirect('login')
def token_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return view_func(request, *args, **kwargs)
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return JsonResponse({'error': '未提供令牌'}, status=401)
        token = auth_header.split(' ')[1]
        token_path = os.path.join(settings.BASE_DIR, 'tokens.json')
        if not os.path.exists(token_path):
            return JsonResponse({'error': '令牌无效'}, status=401)
        with open(token_path, 'r') as f:
            tokens = json.load(f)
        if token not in tokens or tokens[token]['expires_at'] < time.time():
            return JsonResponse({'error': '令牌已过期'}, status=401)
        request.user_info = tokens[token]['user']
        return view_func(request, *args, **kwargs)
    return _wrapped_view
@token_required
def index(request):
    banji_path = os.path.join(settings.BASE_DIR, 'banji.txt')
    with open(banji_path, 'r', encoding='utf-8') as f:
        classes = [line.strip() for line in f if line.strip()]
    selected_student = None
    selected_class = None
    current_reset_time = get_current_reset_time()
    last_selected_class = request.session.get('last_selected_class')
    last_selected_student = request.session.get('last_selected_student')
    user = request.session.get('user')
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
                    # 修改这里：将Attendance.objects.create()替换为直接创建对象并保存
                    attendance = Attendance(
                        student_name=selected_student,
                        class_name=selected_class,
                        timestamp=timezone.now().isoformat()
                    )
                    attendance.save()
                else:
                    selected_student = "所有学生都已点名"
                    # 修改这里：统一使用isoformat()
                    attendance = Attendance(
                        student_name="点名完成",
                        class_name=selected_class,
                        timestamp=timezone.now().isoformat()  # 添加isoformat()
                    )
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
    
    # Replace ORM queries with manual counting
    all_attendance = Attendance.all()
    
    # Recent attendance by date (last 7 days)
    date_counts = {}
    for record in all_attendance:
        date = record.timestamp.split('T')[0]  # Use dot notation instead of ["]
        date_counts[date] = date_counts.get(date, 0) + 1
    recent_attendance = sorted([{'timestamp__date': k, 'date_count': v} for k, v in date_counts.items()], 
                              key=lambda x: x['timestamp__date'], reverse=True)[:7]
    
    # Class totals
    class_counts = {}
    for record in all_attendance:
        class_name = record.class_name  # Use dot notation instead of ["]
        class_counts[class_name] = class_counts.get(class_name, 0) + 1
    class_totals = sorted([{'class_name': k, 'total': v} for k, v in class_counts.items()],
                         key=lambda x: x['total'], reverse=True)
    
    return render(request, 'index.html', {
        'classes': classes,
        'selected_student': selected_student,
        'selected_class': selected_class,
        'current_reset_time': current_reset_time,
        'recent_attendance': recent_attendance,
        'class_totals': class_totals,
        'user': user
    })
def change_password_view(request):
    if request.method == 'GET':
        return render(request, 'change_password.html')
    user = request.session.get('user')
    if not user:
        messages.error(request, '请先登录')
        return redirect('login')
    old_password = request.POST.get('old_password')
    new_password = request.POST.get('new_password')
    confirm_password = request.POST.get('confirm_password')
    if not all([old_password, new_password, confirm_password]):
        messages.error(request, '所有字段都必须填写')
        return render(request, 'change_password.html')
    if new_password != confirm_password:
        messages.error(request, '新密码和确认密码不一致')
        return render(request, 'change_password.html')
    if user['type'] == 'student':
        school_dir = os.path.join(settings.BASE_DIR, 'xinxi', user['school'])
        class_file = os.path.join(school_dir, f'{user["class"]}.txt')
        if not os.path.exists(class_file):
            messages.error(request, '班级文件不存在')
            return redirect('login')
        student_found = False
        updated_lines = []
        with open(class_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    updated_lines.append(line)
                    continue
                if '|' in line:
                    name, pwd = line.split('|', 1)
                    if name == user['name']:
                        student_found = True
                        if hashlib.md5(old_password.encode()).hexdigest() != pwd:
                            messages.error(request, '旧密码错误')
                            return render(request, 'change_password.html')
                        updated_lines.append(f'{name}|{hashlib.md5(new_password.encode()).hexdigest()}')
                    else:
                        updated_lines.append(line)
                else:
                    if line == user['name']:
                        student_found = True
                        updated_lines.append(f'{line}|{hashlib.md5(new_password.encode()).hexdigest()}')
                    else:
                        updated_lines.append(line)
        if not student_found:
            messages.error(request, '学生信息不存在')
            return redirect('login')
        with open(class_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(updated_lines) + '\n')
        messages.success(request, '密码修改成功')
        return redirect('index')
def profile(request):
    user = request.session.get('user')
    if not user:
        messages.error(request, '请先登录')
        return redirect('login')
    return render(request, 'profile.html', {'user': user})
def manage_schedule(request):
    user = request.session.get('user')
    if not user or user['type'] != 'class_teacher':
        messages.error(request, '您没有权限访问此页面')
        return redirect('index')
    try:
        class_obj = Class.get(name=user['class'])
        if not class_obj:
            raise Exception('未找到班级')
    except Exception as e:
        messages.error(request, f'未找到您的班级信息: {str(e)}')
        return redirect('index')
    if request.method == 'POST':
        course_id = request.POST.get('course')
        day_of_week = request.POST.get('day_of_week')
        start_section = request.POST.get('start_section')
        end_section = request.POST.get('end_section')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        if all([course_id, day_of_week, start_section, end_section, start_date, end_date]):
            try:
                course = Course.get(id=int(course_id))
                if not course:
                    raise Exception('课程不存在')
                schedule = Schedule(
                    class_name=class_obj.name,
                    course_id=course.id,
                    day_of_week=int(day_of_week),
                    start_section=int(start_section),
                    end_section=int(end_section),
                    start_date=start_date,
                    end_date=end_date
                )
                if not schedule.save():
                    raise Exception('保存课程表失败')
                messages.success(request, '课程表添加成功')
            except Exception as e:
                messages.error(request, f'添加失败: {str(e)}')
        else:
            messages.error(request, '请填写所有必填字段')
        return redirect('manage_schedule')
    courses = Course.all()
    schedules = Schedule.filter(class_name=class_obj.name)
    return render(request, 'schedule.html', {'courses': courses, 'schedules': schedules, 'class_obj': class_obj})
def view_schedule(request):
    user = request.session.get('user')
    if not user:
        messages.error(request, '请先登录')
        return redirect('login')
    if user['type'] == 'student':
        try:
            # 将Class.objects.get()改为Class.get()
            class_obj = Class.get(name=user['class'])
            if not class_obj:
                raise Exception('未找到班级')
            # 将Schedule.objects.filter()改为Schedule.filter()
            schedules = Schedule.filter(class_name=class_obj.name)
        except Exception as e:
            messages.error(request, f'未找到您的班级信息: {str(e)}')
            schedules = []
    else:
        # 将Schedule.objects.all()改为Schedule.all()
        schedules = Schedule.all()
    return render(request, 'view_schedule.html', {'schedules': schedules})

# 在文件顶部添加OpenAI导入
from openai import OpenAI
import logging

# 在文件末尾添加AI助学视图函数
def ai_assistant_view(request):
    """AI助学功能视图"""
    user = request.session.get('user')
    if not user:
        messages.error(request, '请先登录')
        return redirect('login')
    
    # 配置API信息
    url = 'https://api.siliconflow.cn/v1/'
    api_key = 'sk-fmzqtkzggxeofgocjfjeccyorwxoyarhvbegyfsmjuocsfqn'  # 更新为指定的API密钥
    
    # 初始化客户端
    client = OpenAI(
        base_url=url,
        api_key=api_key
    )
    
    messages_history = []
    response_content = ""
    
    if request.method == 'POST':
        question = request.POST.get('question', '')
        if question:
            try:
                # 构建消息历史
                if 'ai_messages' in request.session:
                    messages_history = request.session['ai_messages']
                else:
                    # 初始化消息历史，添加系统消息
                    messages_history = [{"role": "system", "content": "你是一个AI助学助手，要耐心解答学生的问题。"}]
                
                messages_history.append({"role": "user", "content": question})
                
                # 发送API请求
                response = client.chat.completions.create(
                    model="deepseek-ai/DeepSeek-R1-0528-Qwen3-8B",
                    messages=messages_history,
                    stream=True,  # 改为True启用流式响应
                    max_tokens=4096
                )
                
                # 处理响应
                response_content = ""
                for chunk in response:
                    if chunk.choices[0].delta.content is not None:
                        response_content += chunk.choices[0].delta.content
                
                messages_history.append({"role": "assistant", "content": response_content})
                
                # 保存消息历史到会话
                request.session['ai_messages'] = messages_history
                
                # 添加重定向，确保页面刷新并显示新消息
                return redirect('ai_assistant')
                
            except Exception as e:
                logging.error(f"AI API调用失败: {str(e)}")
                messages.error(request, f'AI助手暂时不可用: {str(e)}')
                return redirect('ai_assistant')
    
    # 清除消息历史的按钮
    if request.method == 'POST' and 'clear_history' in request.POST:
        if 'ai_messages' in request.session:
            del request.session['ai_messages']
        messages.success(request, '聊天历史已清除')
        return redirect('ai_assistant')
    
    return render(request, 'ai_assistant.html', {
        'response_content': response_content,
        'user': user
    })