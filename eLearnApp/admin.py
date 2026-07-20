from django.contrib import admin
from .models import *
from .admin_site import ElearnAdminSite
from django.contrib.auth.models import User, Group
from django.contrib.auth.admin import UserAdmin, GroupAdmin

admin_site = ElearnAdminSite()

admin_site.register(Profile)
admin_site.register(Teacher)
admin_site.register(Student)
admin_site.register(Course)
admin_site.register(Course_Student)

admin_site.register(User, UserAdmin)
admin_site.register(Group, GroupAdmin)