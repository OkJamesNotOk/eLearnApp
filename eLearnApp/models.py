from django.db import models
from django.contrib.auth.models import User
import os, uuid
from django.utils import timezone

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)

    Role_Choices = [
        ("Student", "Student"),
        ("Teacher", "Teacher")
        ]
    role = models.CharField(max_length=7, choices=Role_Choices)

    def __str__(self):
        return f"{self.user.username} - {self.role}"

# create custom file path seperating students files from teacher 
# files and use user id and a randomly generated id to prevent duplicate filenames
def profile_pic_path(instance, filename):
    path = os.path.splitext(filename)[1].lower()
    role = instance.user_profile.role.lower()
    user_id = instance.user_profile.user.id
    unique_id = uuid.uuid4().hex[:8]
    folder = os.path.join("profile_pics", role, "student_" + str(user_id))
    new_name = role + "_" + str(user_id) + "_" + unique_id + path
    return os.path.join(folder, new_name)

class Teacher(models.Model):
    user_profile = models.OneToOneField(Profile, on_delete=models.CASCADE)
    display_name = models.CharField(max_length=50)
    bio = models.TextField(blank=True)
    profile_picture = models.ImageField(upload_to=profile_pic_path, blank=True, null=True)
    last_update = models.DateTimeField(null=True, default=None)

    def __str__(self):
        return self.display_name

class Student(models.Model):
    user_profile = models.OneToOneField(Profile, on_delete=models.CASCADE)
    display_name = models.CharField(max_length=50)
    bio = models.TextField(blank=True)
    profile_picture = models.ImageField(upload_to=profile_pic_path, blank=True, null=True)
    last_update = models.DateTimeField(null=True, default=None)
    def __str__(self):
        return self.display_name

class Course(models.Model):
    title = models.CharField(max_length=200)
    short_description = models.TextField(blank=True)
    detail_description = models.TextField(blank=True)
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name="courses_taught")
    students = models.ManyToManyField(Student, through='Course_Student', related_name="courses_enrolled")

    def __str__(self):
        return self.title
    
class Course_Student(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    
    class Meta:
        unique_together = ("course", "student")

    def __str__(self):
        return f'[{self.course.title}]-[{self.student.display_name}]'

# create custom file path for teacher course content
def content_file_path(instance, filename):
    path = os.path.splitext(filename)[1].lower()
    course_id = instance.course.id
    unique_id = uuid.uuid4().hex[:8]
    folder = os.path.join(
        "course_content", 
        "course_" + str(course_id),
        )
    new_name = "attachment_" + unique_id + path
    return os.path.join(folder, new_name)
   
class course_content(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="contents")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.IntegerField(default=0)
    deadline = models.DateTimeField(null=True, blank=True)
    attachment = models.FileField(upload_to=content_file_path, blank=True, null=True)
    def __str__(self):
        return f"{self.course.title} - {self.title}"

# create custom file path for student submissions to course content
def submission_file_path(instance, filename):
    path = os.path.splitext(filename)[1].lower()
    user_id = instance.student.user_profile.user.id
    content_id = instance.content.id
    unique_id = uuid.uuid4().hex[:8]
    folder = os.path.join(
        "submissions", 
        "user_" + str(user_id),
        "content_" + str(content_id)
        )
    new_name = "student_" + str(user_id) + "_" + str(content_id) + "_" + unique_id + path
    return os.path.join(folder, new_name)
        
class Content_submission(models.Model):
    content = models.ForeignKey(course_content, on_delete=models.CASCADE, related_name="submissions")
    title = models.CharField(max_length=200, blank=True)
    submission_txt = models.TextField(blank=True)
    submission_file = models.FileField(upload_to=submission_file_path, blank=True, null=True)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)

class Course_feedback(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="feedbacks")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="course_feedbacks")
    feedback = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("course", "student")

    def __str__(self):
        return f"{self.course.title} - {self.student.display_name}"

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Notification to {self.user.username} ({'read' if self.is_read else 'unread'})"