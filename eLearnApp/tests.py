from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

from rest_framework.test import APIClient

from .models import *

# dummy data create function
class BaseSetupMixin:
    def create_teacher(self, username="teacher1", password="pass123.", display_name="Teacher 1"):
        user = User.objects.create_user(username=username, password=password)
        profile = Profile.objects.create(user=user, role="Teacher")
        teacher = Teacher.objects.create(user_profile=profile, display_name=display_name)
        return user, teacher

    def create_student(self, username="student1", password="pass123.", display_name="Student 1"):
        user = User.objects.create_user(username=username, password=password)
        profile = Profile.objects.create(user=user, role="Student")
        student = Student.objects.create(user_profile=profile, display_name=display_name)
        return user, student

    def create_course(self, teacher, title="Sus"):
        return Course.objects.create(
            title=title,
            short_description="Ah!",
            detail_description="blah blah blah",
            teacher=teacher
        )
    
    def create_content(self, course, title="Content 1", order=1):
        return course_content.objects.create(
            course=course,
            title=title,
            description="Content Description",
            order=order
        )

# test notifications signals
class NotificationSignalTests(TestCase, BaseSetupMixin):
    def test_enrolment_notification(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()        
        course = self.create_course(teacher, title="Math")
        Course_Student.objects.create(course=course, student=student)

        notif_qs = Notification.objects.filter(user=teacher_user, is_read=False)
        # after enrolment, a notification is created for teacher, exacly one notification should exist
        self.assertEqual(notif_qs.count(), 1)

    def test_new_content_notification(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher, title="Chemistry")

        Course_Student.objects.create(course=course, student=student)
        Notification.objects.all().delete()

        course_content.objects.create(
            course=course,
            title="Week 1",
            description="intro",
            order=1
        )

        # after new content is added, send 1 notification to enrolled students, exacly 1 notification should exists
        notif_qs = Notification.objects.filter(user=student_user, is_read=False)
        self.assertEqual(notif_qs.count(), 1)

    def test_remove_student_notification(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher, title="Math")

        cs = Course_Student.objects.create(course=course, student=student)
        Notification.objects.all().delete()

        cs.delete()

        # when a student is removed from a course, they should receive one notification
        notif_qs = Notification.objects.filter(user=student_user, is_read=False)
        self.assertEqual(notif_qs.count(), 1)

class RemoveStudentTests(TestCase, BaseSetupMixin):

    # removing a student must use POST. GET should return 405 
    def test_remove_student_non_post(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher)
        Course_Student.objects.create(course=course, student=student)

        self.client.login(username=teacher_user.username, password="pass123.")
        url = reverse("remove_student", args=[course.id, student.id])

        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 405)

    # student does not have permission to remove another student, should return 401 
    def test_student_cannot_remove_student(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher)
        Course_Student.objects.create(course=course, student=student)

        self.client.login(username=student_user.username, password="pass123.")
        url = reverse("remove_student", args=[course.id, student.id])

        resp = self.client.post(url)
        self.assertEqual(resp.status_code, 401)

    # only course owner has permission to remove enrolled students, a different teacher should return 401
    def test_teacher_remove(self):
        owner_user, owner_teacher = self.create_teacher(username="owner", display_name="Owner")
        other_user, other_teacher = self.create_teacher(username="other", display_name="Other")
        student_user, student = self.create_student()
        course = self.create_course(owner_teacher)

        Course_Student.objects.create(course=course, student=student)

        self.client.login(username=other_user.username, password="pass123.")
        url = reverse("remove_student", args=[course.id, student.id])

        resp = self.client.post(url)
        self.assertEqual(resp.status_code, 401)

    # verify that the removal request succeeds, return 200 or 302
    def test_teacher_owner_remove(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher)

        Course_Student.objects.create(course=course, student=student)

        self.client.login(username=teacher_user.username, password="pass123.")
        url = reverse("remove_student", args=[course.id, student.id])

        resp = self.client.post(url, follow=True)
        self.assertIn(resp.status_code, [200, 302])

class ApiPermissionTests(TestCase, BaseSetupMixin):
    def setUp(self):
        self.api = APIClient()

    # a teacher should be able to create a course through the api
    def test_teacher_can_create_course(self):
        teacher_user, teacher = self.create_teacher()
        
        self.api.force_authenticate(user=teacher_user)
        resp = self.api.post("/api/courses/", {
            "title": "API Course",
            "short_description": "short",
            "detail_description": "detail"
        }, format="json")
        self.assertIn(resp.status_code, [200, 201])

    def test_student_api_returns_self(self):
        teacher_user, teacher = self.create_teacher()
        s1_user, s1 = self.create_student(username="s1", display_name="S1")
        s2_user, s2 = self.create_student(username="s2", display_name="S2")

        self.api.force_authenticate(user=s1_user)
        resp = self.api.get("/api/student/")

        data = resp.json()
        # student can only view their own profile ,should return s1
        self.assertEqual(data[0]["display_name"], "S1")

    def test_teacher_api_returns_students(self):
        teacher_user, teacher = self.create_teacher()
        s1_user, s1 = self.create_student(username="s1", display_name="S1")
        s2_user, s2 = self.create_student(username="s2", display_name="S2")

        self.api.force_authenticate(user=teacher_user)
        resp = self.api.get("/api/student/")

        data = resp.json()
        names = {x["display_name"] for x in data}
        # verify that both s1 and s2 are returned, should return true
        self.assertTrue({"S1", "S2"}.issubset(names))

class EnrollCourseTests(TestCase, BaseSetupMixin):
    def test_student_enrol(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher, title="Math")

        self.client.login(username=student_user.username, password="pass123.")
        url = reverse("enroll_course", args=[course.id])

        resp = self.client.post(url, follow=True)
        # verify that an enrolment record exist
        self.assertTrue(
            Course_Student.objects.filter(course=course, student=student).exists()
        )

    def test_teacher_cannot_enrol(self):
        teacher_user, teacher = self.create_teacher()
        course = self.create_course(teacher, title="Math")

        self.client.login(username=teacher_user.username, password="pass123.")
        url = reverse("enroll_course", args=[course.id])

        resp = self.client.post(url)
        # teacher enrolling in course should return 401 unauthorized
        self.assertEqual(resp.status_code, 401)

    def test_enroll_course_non_post(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher, title="Math")

        self.client.login(username=student_user.username, password="pass123.")
        url = reverse("enroll_course", args=[course.id])

        resp = self.client.get(url)
        # non post requests return 405
        self.assertEqual(resp.status_code, 405)

    def test_cannot_enroll_twice(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher, title="Math")

        Course_Student.objects.create(course=course, student=student)

        self.client.login(username=student_user.username, password="pass123.")
        url = reverse("enroll_course", args=[course.id])

        resp = self.client.post(url, follow=True)
        # there should only be one combination of course and student for each course and each student
        self.assertEqual(
            Course_Student.objects.filter(course=course, student=student).count(),1
        )

class CreateCourseTests(TestCase, BaseSetupMixin):
    def test_teacher_can_create_course(self):
        teacher_user, teacher = self.create_teacher()
        self.client.login(username=teacher_user.username, password="pass123.")
        url = reverse("create_course")
        resp = self.client.post(url, {
            "title": "Math",
            "short_description": "Algebra",
            "detail_description": "Calculus"
        }, follow=True)
        # verify successful creation and number of course should be 1
        self.assertTrue(Course.objects.filter(title="Math", teacher=teacher).exists())

    def test_student_cannot_create_course(self):
        student_user, student = self.create_student()
        self.client.login(username=student_user.username, password="pass123.")
        url = reverse("create_course")
        resp = self.client.get(url)
        # students cannot access create course page, should return 401 unauthorized
        self.assertEqual(resp.status_code, 401)

class CourseOwnerPermissionTests(TestCase, BaseSetupMixin):
    def test_owner_edit_course(self):
        owner_user, owner_teacher = self.create_teacher(username="owner")
        course = self.create_course(owner_teacher, title="Old")

        self.client.login(username=owner_user.username, password="pass123.")
        url = reverse("course_edit", args=[course.id])

        resp = self.client.post(url, {
            "title": "New",
            "short_description": "New short",
            "detail_description": "New detail"
        }, follow=True)        
        course.refresh_from_db()

        # verify the change is successful
        self.assertEqual(course.title, "New")
    
    def test_non_owner_cannot_edit(self):
        owner_user, owner_teacher = self.create_teacher(username="owner")
        other_user, other_teacher = self.create_teacher(username="not")
        course = self.create_course(owner_teacher, title="Old")

        self.client.login(username=other_user.username, password="pass123.")
        url = reverse("course_edit", args=[course.id])

        resp = self.client.post(url, {
            "title": "New",
            "short_description": "New Short",
            "detail_description": "New Detail"
        })
        # return 401 unauthorized when non owner attempt to edit a course
        self.assertEqual(resp.status_code, 401)

    def test_owner_delete_course(self):
        owner_user, owner_teacher = self.create_teacher(username="owner")
        course = self.create_course(owner_teacher, title="Math")

        self.client.login(username=owner_user.username, password="pass123.")
        url = reverse("course_delete", args=[course.id])

        resp = self.client.post(url, follow=True)
        # verify the course is deleted
        self.assertFalse(Course.objects.filter(id=course.id).exists())

    def test_course_delete_non_post(self):
        owner_user, owner_teacher = self.create_teacher(username="owner")
        course = self.create_course(owner_teacher)

        self.client.login(username=owner_user.username, password="pass123.")
        url = reverse("course_delete", args=[course.id])

        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 405)
    
class CourseContentTests(TestCase, BaseSetupMixin):
    def test_owner_add_content(self):
        teacher_user, teacher = self.create_teacher()
        course = self.create_course(teacher)

        self.client.login(username=teacher_user.username, password="pass123.")
        url = reverse("content_add", args=[course.id])

        resp = self.client.post(url, {
            "title": "Week 1",
            "description": "Introduction",
            "order": 1
        }, follow=True)
        # verify that the course content title returns Week 1
        self.assertTrue(course_content.objects.filter(course=course, title="Week 1").exists())

    def test_student_unauthorized(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher)

        self.client.login(username=student_user.username, password="pass123.")
        url = reverse("content_add", args=[course.id])

        resp = self.client.get(url)
        # students cannot access course content add page, should return 401 unauthorized        
        self.assertEqual(resp.status_code, 401)

    def test_non_owner_edit_content(self):
        owner_user, owner_teacher = self.create_teacher(username="owner")
        other_user, other_teacher = self.create_teacher(username="not")
        course = self.create_course(owner_teacher)
        content = self.create_content(course)

        self.client.login(username=other_user.username, password="pass123.")
        url = reverse("content_edit", args=[content.id])

        resp = self.client.post(url, {
            "title": "Edited",
            "description": "Changed",
            "order": 1
        })
        # should return 401 unauthorized
        self.assertEqual(resp.status_code, 401)

    def test_owner_delete_content(self):
        teacher_user, teacher = self.create_teacher()
        course = self.create_course(teacher)
        content = self.create_content(course)

        self.client.login(username=teacher_user.username, password="pass123.")
        url = reverse("content_delete", args=[content.id])

        resp = self.client.post(url, follow=True)
        # verify that the course is deleted
        self.assertFalse(course_content.objects.filter(id=content.id).exists())

class ContentSubmissionTests(TestCase, BaseSetupMixin):
    def test_student_submit_content(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher)
        content = self.create_content(course)

        Course_Student.objects.create(course=course, student=student)

        self.client.login(username=student_user.username, password="pass123.")
        url = reverse("content_submit", args=[content.id])

        resp = self.client.post(url, {
            "title": "New",
            "submission_txt": "text"
        }, follow=True)

        self.assertTrue(Content_submission.objects.filter(content=content, student=student).exists())

    def test_non_enrolled_student_submit(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher)
        content = self.create_content(course)

        self.client.login(username=student_user.username, password="pass123.")
        url = reverse("content_submit", args=[content.id])

        resp = self.client.get(url)
        # non enrolled students cannot access content and submnission, return with 401 unauthorized
        self.assertEqual(resp.status_code, 401)

    def test_teacher_submit_content(self):
        teacher_user, teacher = self.create_teacher()
        course = self.create_course(teacher)
        content = self.create_content(course)

        self.client.login(username=teacher_user.username, password="pass123.")
        url = reverse("content_submit", args=[content.id])

        resp = self.client.get(url)
        # teachers cannot access content and submnission for students, return with 401 unauthorized
        self.assertEqual(resp.status_code, 401)

class ContentSubmissionsTests(TestCase, BaseSetupMixin):
    def test_owner_view_submissions(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher)
        content = self.create_content(course)

        Course_Student.objects.create(course=course, student=student)
        Content_submission.objects.create(
            content=content,
            student=student,
            title="Work",
            submission_txt="Answer"
        )

        self.client.login(username=teacher_user.username, password="pass123.")
        url = reverse("content_submissions", args=[content.id])

        resp = self.client.get(url)
        # should return 200 
        self.assertEqual(resp.status_code, 200)

    def test_student_view_submissions(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher)
        content = self.create_content(course)

        self.client.login(username=student_user.username, password="pass123.")
        url = reverse("content_submissions", args=[content.id])

        resp = self.client.get(url)
        # students cannot access content submissions page for teachers, should return 401 unauthorized
        self.assertEqual(resp.status_code, 401)

class CourseFeedbackTests(TestCase, BaseSetupMixin):
    def test_student_submit_feedback(self):
        teacher_user, teacher = self.create_teacher()
        student_user, student = self.create_student()
        course = self.create_course(teacher)

        self.client.login(username=student_user.username, password="pass123.")
        url = reverse("course_detail", args=[course.id])

        resp = self.client.post(url, {
            "action": "course_feedback",
            "feedback": "helpful"
        }, follow=True)
        # verify that the feedback exists
        self.assertTrue(Course_feedback.objects.filter(course=course, student=student).exists())

class UserSearchApiTests(TestCase, BaseSetupMixin):
    def setUp(self):
        self.api = APIClient()

    def test_teacher_search_users(self):
        teacher_user, teacher = self.create_teacher(username="teach1", display_name="teacher")
        s1_user, s1 = self.create_student(username="student1", display_name="Student 1")
        s2_user, s2 = self.create_student(username="student2", display_name="Student 2")

        self.api.force_authenticate(user=teacher_user)
        resp = self.api.get("/api/users/?q=student1")
        # successful search
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        # check for search result
        student_names = [x["display_name"] for x in data["students"]]
        self.assertIn("Student 1", student_names)
        self.assertNotIn("Student 2", student_names)

    def test_student_search_users(self):
        student_user, student = self.create_student()

        self.api.force_authenticate(user=student_user)
        resp = self.api.get("/api/users/?q=test")
        # students cannot use api search user function, return 403
        self.assertEqual(resp.status_code, 403)