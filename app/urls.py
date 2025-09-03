from django.urls import path
from . import views

urlpatterns = [
    path('download/client', views.download_client, name='download_client'),
    # 添加教学工具相关路由
    path('teaching_tools/', views.teaching_tools, name='teaching_tools'),
    path('teaching_tools/<str:filename>/', views.tool_detail, name='tool_detail'),
    path('generate_teaching_tool/', views.generate_teaching_tool, name='generate_teaching_tool'),
    path('save_custom_tool/', views.save_custom_tool, name='save_custom_tool'),
]