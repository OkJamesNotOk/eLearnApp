from rest_framework import viewsets, permissions
from rest_framework.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Q

from .models import Profile, Teacher, Student, Course, course_content
from .serializers import TeacherSerializer, StudentSerializer, CourseSerializer, course_contentSerializer
from .permissions import IsTeacher, IsTeacherOwnCourse, IsTeacherOwnContent

def get_role_obj(user):
    # returns role and role_obj

    # profile = Profile instance
    profile = get_object_or_404(Profile, user=user)

    # role = Teacher or Student
    role = profile.role

    # role_onbj = Teacher or Student instance based on role
    if role == "Teacher":
        role_obj = get_object_or_404(Teacher, user_profile=profile)
    elif role == "Student":
        role_obj = get_object_or_404(Student, user_profile=profile)
    else:
        return None, None

    return role, role_obj

# api view for teachers
class TeacherViewSet(viewsets.ModelViewSet):
    serializer_class = TeacherSerializer
    permission_classes = [permissions.IsAuthenticated, IsTeacher]

    def get_queryset(self):
        user = self.request.user
        role, obj = get_role_obj(user)
        if role == "Teacher":
            return Teacher.objects.all().order_by("display_name")
        return Teacher.objects.none()
    
# api view for students
class StudentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = StudentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        role, obj = get_role_obj(user)
        if role == "Teacher":
            return Student.objects.all().order_by("display_name")
        if role == "Student":
            return Student.objects.all().filter(id=obj.id)
        return Student.objects.none()

# api view for courses, any user can see courses but only teacher can create, update and delete courses, and teacher can only update and delete their own courses
class CourseViewSet(viewsets.ModelViewSet):
    serializer_class = CourseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        role, obj = get_role_obj(user)

        if obj is None:
            return Course.objects.none()
        if role == "Teacher":
            return Course.objects.all()

        if role == "Student":
            return Course.objects.filter(students=obj)

        return Course.objects.none()
    
    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy"]:
            return [permissions.IsAuthenticated(), IsTeacherOwnCourse()]
        return [permissions.IsAuthenticated()]
    
    def perform_create(self, serializer):
        user = self.request.user
        role, obj = get_role_obj(user)
        if role != "Teacher":
            raise PermissionDenied("Only teachers can create courses.")
        serializer.save(teacher=obj)

# api view for searching teachers and students
class UserSearchAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsTeacher]

    def get(self, request):
        q = (request.GET.get("q") or "").strip()

        teachers = Teacher.objects.filter(
            Q(display_name__icontains=q) |
            Q(user_profile__user__username__icontains=q)
        ).order_by("display_name")

        students = Student.objects.filter(
            Q(display_name__icontains=q) |
            Q(user_profile__user__username__icontains=q)
        ).order_by("display_name")

        return Response({
            "q": q,
            "teachers": TeacherSerializer(teachers, many=True).data,
            "students": StudentSerializer(students, many=True).data
        })

# apiview for course content, only teacher can create, update and delete course content, 
# and teacher can only update and delete their own course content 
class course_contentViewSet(viewsets.ModelViewSet):
    serializer_class = course_contentSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        user = self.request.user
        role, obj = get_role_obj(user)

        if obj is None:
            return course_content.objects.none()

        if role == "Teacher":
            return course_content.objects.filter(
                course__teacher=obj
            ).order_by("course__title", "order", "id")

        if role == "Student":
            return course_content.objects.filter(
                course__students=obj
            ).order_by("course__title", "order", "id")

        return course_content.objects.none()
    
    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy"]:
            return [permissions.IsAuthenticated(), IsTeacherOwnContent()]
        return [permissions.IsAuthenticated()]
    
    def perform_create(self, serializer):
        user = self.request.user
        role, obj = get_role_obj(user)

        if role != "Teacher":
            raise PermissionDenied("Only teachers can create course content.")

        course = serializer.validated_data.get("course")
        if course.teacher != obj:
            raise PermissionDenied("Only the course owner can add content.")

        serializer.save()