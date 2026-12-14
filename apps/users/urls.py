from django.urls import path

from .views import (
    AdminUserDetailAPIView,
    AdminUserListCreateAPIView,
    ChangePasswordAPIView,
    LoginAPIView,
    LogoutAPIView,
    NotificationListAPIView,
    NotificationMarkAllReadAPIView,
    NotificationMarkReadAPIView,
    PasswordResetConfirmAPIView,
    PasswordResetRequestAPIView,
    ProfileAPIView,
    RegisterAPIView,
    SystemSettingsAPIView,
)

urlpatterns = [
    path('auth/register', RegisterAPIView.as_view(), name='api-auth-register'),
    path('auth/login', LoginAPIView.as_view(), name='api-auth-login'),
    path('auth/logout', LogoutAPIView.as_view(), name='api-auth-logout'),
    path('auth/profile', ProfileAPIView.as_view(), name='api-auth-profile'),
    path('auth/change-password', ChangePasswordAPIView.as_view(), name='api-auth-change-password'),
    path('auth/password-reset', PasswordResetRequestAPIView.as_view(), name='api-auth-password-reset'),
    path('auth/password-reset/confirm', PasswordResetConfirmAPIView.as_view(), name='api-auth-password-reset-confirm'),
    path('notifications', NotificationListAPIView.as_view(), name='api-notifications-list'),
    path('notifications/read-all', NotificationMarkAllReadAPIView.as_view(), name='api-notifications-read-all'),
    path('notifications/<int:pk>/read', NotificationMarkReadAPIView.as_view(), name='api-notifications-read'),
    path('admin/users', AdminUserListCreateAPIView.as_view(), name='api-admin-users-list'),
    path('admin/users/<int:pk>', AdminUserDetailAPIView.as_view(), name='api-admin-users-detail'),
    path('admin/settings', SystemSettingsAPIView.as_view(), name='api-admin-settings'),
]
