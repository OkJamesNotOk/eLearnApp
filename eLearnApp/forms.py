from django import forms
from django.forms import ModelForm
from .models import *
from django.contrib.auth.models import User

class UserRegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput())

    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "username", 
            "email", 
            "password",
        ]

class RoleForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["role"]

class TeacherForm(forms.ModelForm):
    class Meta:
        model = Teacher
        fields = [ "profile_picture", "display_name", "bio"]

class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = [ "profile_picture", "display_name", "bio"]

class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ["title", "short_description", "detail_description"]

class CourseContentForm(forms.ModelForm):
    deadline = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(
            attrs={
                "type": "datetime-local",
                "class": "form-control",
            }
        ),
        input_formats=["%Y-%m-%dT%H:%M"],
    )
    class Meta:
        model = course_content
        fields = ["title", "description", "order", "deadline", "attachment"]

class ContentSubmissionForm(forms.ModelForm):
    class Meta:
        model = Content_submission
        fields = ["title", "submission_txt", "submission_file"]
    
class CourseFeedbackForm(forms.ModelForm):
    class Meta:
        model = Course_feedback
        fields = ["feedback"]

class UserSearchForm(forms.Form):
    q = forms.CharField(
        required=False,
        max_length=100,
        label="Search",
        widget=forms.TextInput(attrs={"placeholder": "name or username"})
    )