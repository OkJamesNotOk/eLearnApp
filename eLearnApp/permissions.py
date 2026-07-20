from rest_framework.permissions import BasePermission
from rest_framework import viewsets, permissions
from rest_framework.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from .models import Profile
 
class IsTeacher(BasePermission):
    def has_permission(self, request,view):
        # only allow authenticated users to access teacher objects
        if not request.user or not request.user.is_authenticated:
            return False
        profile = get_object_or_404(Profile, user=request.user)
        return profile.role == "Teacher"

    def has_object_permission(self, request, view, obj):
        # returns True if current user is admin
        if request.user.is_staff:
            return True

        # returns True if object belongs to current user
        return obj.user_profile.user == request.user

# A course object can be seen by any user but can only be modified by teacher who owns the course
class IsTeacherOwnCourse(BasePermission):

    def has_permission(self, request,view):
        # only allow authenticated users to access teacher objects
        if not request.user or not request.user.is_authenticated:
            return False
        profile = get_object_or_404(Profile, user=request.user)
        return profile.role == "Teacher"

    def has_object_permission(self, request, view, obj):
        # check if request method is read only
        if request.method in permissions.SAFE_METHODS:
            return True
        # if request method is not read only, check for permission
        # retrue if course belongs to current user, obj is course
        return obj.teacher.user_profile.user == request.user

class IsTeacherOwnContent(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        profile = get_object_or_404(Profile, user=request.user)
        return profile.role == "Teacher"

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        # obj is course_content
        return obj.course.teacher.user_profile.user == request.user
    