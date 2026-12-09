
from django.urls import path
from django.shortcuts import redirect
from . import views

urlpatterns = [
    path('', lambda request: redirect('login'), name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('shifts/', views.available_shifts, name='available_shifts'),
    path('signup/<int:shift_id>/', views.signup_for_shift, name='signup_for_shift'),
    path('my-shifts/', views.my_shifts, name='my_shifts'),
    path('cancel-shift/<int:signup_id>/', views.cancel_signup, name='cancel_signup'),
    path('create-event/', views.create_event, name='create_event'),
    path('create-shift/', views.create_shift, name='create_shift'),
    path('logout/', views.user_logout, name='logout'),
]
