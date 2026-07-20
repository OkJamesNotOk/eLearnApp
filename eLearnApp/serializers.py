from rest_framework import serializers
from .models import Teacher, Student, Course, course_content

class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = ("id", "display_name", "bio", "last_update", "profile_picture")
        read_only_fields = ("last_update",)

class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = ("id", "display_name", "bio", "last_update", "profile_picture")
        read_only_fields = ("last_update",)

class CourseSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(
        source = "teacher.display_name",
        read_only = True
    )

    class Meta:
        model = Course
        fields = ("id", "title", "short_description", "detail_description", "teacher_name")

    def validate_title(self, value):
        value = value.strip()
        if len(value) == 0:
            raise serializers.ValidationError("Course title cannot be empty")
        return value
    
class course_contentSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(
        source="course.title",
        read_only=True
    )

    class Meta:
        model = course_content
        fields = (
            "id",
            "course",
            "course_title",
            "title",
            "description",
            "order",
            "deadline",
            "attachment",
        )
    
    def validate_title(self, value):
        value = value.strip()
        if len(value) == 0:
            raise serializers.ValidationError("Content title cannot be empty")
        return value