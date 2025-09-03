from django.contrib import admin
from django.urls import path, include  # 确保导入了include
from call import views
from call.views import manage_banji, manage_students, login_view, get_classes, change_password_view, register, profile, manage_schedule, view_schedule, ai_assistant_view
from English.views import english_random_word  # 导入视图函数

urlpatterns = [
    path('banji/', manage_banji, name='manage_banji'),
    path('students/<str:class_id>/', manage_students, name='manage_students'),
    path("admin/", admin.site.urls),
    path("", views.index, name="index"),
    path("jilu/", views.attendance_statistics, name="attendance_statistics"),
    path('login/', login_view, name='login'),
    path('register/', register, name='register'),
    path('change_password/', change_password_view, name='change_password'),
    path('get_classes/', get_classes, name='get_classes'),
    path('call/', include('call.urls')), 
    path('', include('app.urls')),
    path('profile/', profile, name='profile'),
    path('manage_schedule/', manage_schedule, name='manage_schedule'),
    path('view_schedule/', view_schedule, name='view_schedule'),
    path('ai_assistant/', ai_assistant_view, name='ai_assistant'), 
    path('english/', include('English.urls')),
    path('random_word/', english_random_word, name='english_random_word'),
]