from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    # authentication endpoint
    
    path('register/',views.register, name='register'),
    path('login/',views.login, name='login'),
    
    path('logout/', views.logout , name='logout'),
    
    #Token management 
    
    path('token/refresh/', TokenRefreshView.as_view(),name='token_refresh'),
    path('token/refresh/custom', views.token_refresh_custom, name='token_refresh_custom'),
    path('validate/' ,views.validated_token , name='validated_token'),
    
    # User profile 
    path('profile/', views.user_profile, name='user_profile'),
    
    # Email verfification
    
    path('verify-email/', views.verify_email,name='verify_email'),
    
    path('resend_verification/', views.resend_verification_email, name='resend_verification_email'),
    
    path('send-verification/', views.sent_verfication_email_authenticated,name='sent_verfication_email_authenticated'),
    
    
]
