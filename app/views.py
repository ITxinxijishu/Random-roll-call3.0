from django.http import FileResponse, HttpResponse
from django.shortcuts import render, redirect
from django.http import HttpResponse, FileResponse
from django.conf import settings
import os
import glob
import requests
import json
import re
from django.contrib import messages

# 下载客户端文件视图函数
def download_client(request):
    # 客户端文件路径（假设客户端文件放在static/downloads目录下）
    client_path = os.path.join(settings.STATIC_ROOT, 'downloads', 'client.exe')
    
    # 检查文件是否存在
    if not os.path.exists(client_path):
        return HttpResponse("客户端文件不存在", status=404)
    
    # 返回文件下载响应
    response = FileResponse(open(client_path, 'rb'))
    response['Content-Type'] = 'application/octet-stream'
    response['Content-Disposition'] = f'attachment; filename="{os.path.basename(client_path)}"'
    return response

# 教学工具页面视图函数
def teaching_tools(request):
    # 获取templates/jiaoju目录下的所有教学工具文件
    templates_dir = os.path.join(settings.BASE_DIR, 'templates', 'jiaoju')
    
    # 确保目录存在
    if not os.path.exists(templates_dir):
        os.makedirs(templates_dir)
    
    # 查找所有HTML文件作为教学工具
    teaching_tools_files = []
    utility_tools_files = []
    
    try:
        # 查找教学工具
        tool_files = glob.glob(os.path.join(templates_dir, '*.html'))
        for file_path in tool_files:
            file_name = os.path.basename(file_path)
            # 所有在jiaoju目录下的HTML文件都作为教学工具
            teaching_tools_files.append({
                'name': file_name.split('.')[0].replace('_', ' '),
                'filename': file_name
            })
    except Exception as e:
        # 如果出现错误，记录但不中断程序
        print(f"获取教学工具文件时出错: {str(e)}")
    
    context = {
        'teaching_tools': teaching_tools_files,
        'utility_tools': utility_tools_files,
        'tools': teaching_tools_files + utility_tools_files  # 合并所有工具
    }
    
    return render(request, 'teaching_tools.html', context)

# 工具详情页视图函数 - 直接打开HTML文件
def tool_detail(request, filename):
    try:
        # 构建文件路径
        templates_dir = os.path.join(settings.BASE_DIR, 'templates', 'jiaoju')
        file_path = os.path.join(templates_dir, filename)
        
        # 检查文件是否存在
        if not os.path.exists(file_path):
            messages.error(request, f'工具文件"{filename}"不存在！')
            return redirect('teaching_tools')
        
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        # 设置正确的Content-Type头，让浏览器直接打开HTML
        response = HttpResponse(html_content, content_type='text/html')
        
        # 设置Content-Disposition为inline，确保浏览器直接显示而不是下载
        response['Content-Disposition'] = f'inline; filename="{filename}"'
        
        return response
        
    except Exception as e:
        messages.error(request, f'打开工具时出错: {str(e)}')
        return redirect('teaching_tools')

# 生成教学工具视图函数
def generate_teaching_tool(request):
    if request.method == 'POST':
        tool_name = request.POST.get('tool_name')
        prompt = request.POST.get('prompt')
        
        headers = {
            "Authorization": "Bearer sk-fmzqtkzggxeofgocjfjeccyorwxoyarhvbegyfsmjuocsfqn",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "deepseek-ai/DeepSeek-R1-0528-Qwen3-8B",
            "messages": [{
                "role": "user",
                "content": f"请生成一个HTML教学工具，要求：{prompt}\n只返回HTML代码，不包含解释和额外内容，要做的精美一点"
            }]
        }
        
        try:
            response = requests.post(
                "https://api.siliconflow.cn/v1/chat/completions",
                json=payload,
                headers=headers
            )
            
            if response.status_code == 200:
                response_data = response.json()
                html_content = response_data["choices"][0]["message"]["content"]
                
                # 保存到jiaoju目录
                templates_dir = os.path.join(settings.BASE_DIR, 'templates', 'jiaoju')
                os.makedirs(templates_dir, exist_ok=True)
                
                # 清理文件名
                sanitized_name = re.sub(r'[^\w\d-]', '_', tool_name)
                file_path = os.path.join(templates_dir, f"{sanitized_name}.html")
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                
                messages.success(request, f'教学工具"{tool_name}"生成成功！')
            else:
                messages.error(request, f'AI请求失败，状态码: {response.status_code}')
        except Exception as e:
            messages.error(request, f'生成失败: {str(e)}')
        
        return redirect('teaching_tools')
    
    return redirect('teaching_tools')

# 保存自定义工具视图函数
def save_custom_tool(request):
    if request.method == 'POST':
        tool_name = request.POST.get('tool_name')
        html_code = request.POST.get('html_code')
        
        # 验证工具名称
        if not re.match(r'^[a-zA-Z0-9_一-龥]+$', tool_name):
            messages.error(request, '工具名称只能包含字母、数字、下划线和中文')
            return redirect('teaching_tools')
        
        # 设置保存目录为jiaoju
        templates_dir = os.path.join(settings.BASE_DIR, 'templates', 'jiaoju')
        os.makedirs(templates_dir, exist_ok=True)
        
        # 检查文件名是否已存在
        existing_files = []
        for filename in os.listdir(templates_dir):
            if filename.endswith('.html'):
                existing_name = filename[:-5]
                existing_files.append(existing_name)
        
        # 清理文件名
        sanitized_name = re.sub(r'[^\w\d-]', '_', tool_name)
        if sanitized_name in existing_files:
            messages.error(request, f'工具名称"{tool_name}"已存在，请更换名称')
            return redirect('teaching_tools')
        
        # 验证HTML代码不为空
        if not html_code.strip():
            messages.error(request, 'HTML代码不能为空')
            return redirect('teaching_tools')
        
        # 保存文件
        file_path = os.path.join(templates_dir, f"{sanitized_name}.html")
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(html_code)
            messages.success(request, f'自定义教学工具"{tool_name}"添加成功！')
        except Exception as e:
            messages.error(request, f'保存失败: {str(e)}')
        
        return redirect('teaching_tools')
    
    return redirect('teaching_tools')

# 添加在文件末尾
# AI助学助手页面视图函数
def ai_assistant(request):
    return render(request, 'ai_assistant.html')

