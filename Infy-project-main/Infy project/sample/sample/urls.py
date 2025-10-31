"""sample URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path

from base import views
urlpatterns = [
    path("",views.home,name='home'),
    path("register/",views.register,name='register'),
    path("login/",views.login,name='login'),
    path("admin/",views.admin,name="admin"),
    path("admindashboard/",views.admindashboard,name="admindashboard"),
    path("logout/", views.user_logout, name="logout"),
    path("userdashboard/",views.userdashboard,name="userdashboard"),
    path("userlogout/",views.userlogout,name="userlogout"),
    path("start_quiz/", views.start_quiz, name="start_quiz"),
    path("submit_quiz/", views.submit_quiz, name="submit_quiz"),
    path("delete_topic/<int:topic_id>/", views.delete_topic, name="delete_topic"),
    path("profile/", views.user_profile, name="profile"),
    path("results/", views.user_results, name="results"),

]
