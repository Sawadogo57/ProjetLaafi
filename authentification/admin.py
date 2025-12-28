from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html


from django.db.models import Count
from .models import User , EmailVerificationToken

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'full_name','role','is_online_status','is_active','is_staff '
   'created_at','is_verified')
    list_filter=('role','is_online_status','is_active','is_staff '
   'created_at','is_verified')
    search_fields= ('email','first_name','last_name')
    ordering =('-created_at')
    readonly_fields=('created_at','updated_at','last_login')
    
    fieldsets = (
        (None, {
            'fields': (
                'email','password')}),
                ('Personal', {'fields':('first_name','last_name','role')}),
                ('Status',{'fields':('is_online','last_seen','is_active','is_staff','is_superuser','is_verified')}),
                ('Permissions',{'fields':('groups','user_permissions')}),
                ('Important dates',{'fields':('last_login','created_at','updated_at')}),       
        
    )      
    add_fieldsets= (
        (None, {
            'classes': ('wide',),
            'fields': ('email','first_name','last_name','role','password','password_confirm'),
        }),
    )
    
    def is_online_status(self, obj):
        if obj.is_online:
            return format_html('<span style ="color : green;">#</span> En ligne')
        return format_html('<span style ="color : red ;">#</span> Offline')
    is_online_status.status_description ='Status'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related()
    actions =['make_active', 'make_inactive']

    def make_active(self ,request,queryset ):
        updated = queryset.updated
        
        
    