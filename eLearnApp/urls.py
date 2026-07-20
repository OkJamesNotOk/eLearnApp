from django.urls import path, include, re_path
from django.contrib.auth.decorators import login_required
from . import views
from django.conf.urls.static import static
from django.conf import settings
from rest_framework.routers import DefaultRouter
from .api import TeacherViewSet, StudentViewSet, CourseViewSet, UserSearchAPIView, course_contentViewSet

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("accounts/login/", views.loginUser, name="login"),
    path("logout/", views.logoutUser, name="logout"),
    path("student_prof/", views.student_prof, name="student_prof"),
    path("teacher_prof/", views.teacher_prof, name="teacher_prof"),
    path("create_course/", views.create_course, name="create_course"),
    path("enroll/", views.enroll_page, name="enroll"),
    path("enroll_course/<int:course_id>/", views.enroll_course, name="enroll_course"),
    path("course/<int:course_id>/", views.course_detail, name="course_detail"),
    path("course/<int:course_id>/edit/", views.course_edit, name="course_edit"),
    path("course/<int:course_id>/delete/", views.course_delete, name="course_delete"),
    path("course/<int:course_id>/content/add/", views.content_add, name="content_add"),
    path("course/content/<int:content_id>/edit/", views.content_edit, name="content_edit"),
    path("course/content/<int:content_id>/delete/", views.content_delete, name="content_delete"),
    path("course/<int:content_id>/content/view/", views.content_view, name="content_view"),
    path("content/<int:content_id>/submit/", views.content_submit, name="content_submit"),
    path("content/<int:content_id>/submissions/", views.content_submissions, name="content_submissions"),
    path("course/manage/", views.course_manage, name="course_manage"),
    path("api-links/", views.api_links, name="api_links"),
    path("search/users/", views.user_search, name="user_search"),
    path("user/<str:role>/<int:pk>/", views.user_detail, name="user_detail"),
    path("api/users/", UserSearchAPIView.as_view(), name="api-user-search"),
    path("notification/dismiss/<int:notif_id>/", views.dismiss_notif, name="dismiss_notif"),
    path("course/<int:course_id>/remove_student/<int:student_id>/", views.remove_student, name="remove_student"),

    path("chat/", views.chat, name="chat"),
    re_path(r"^chat/(?P<course_id>-?\d+)/$", views.chat_room, name="chat_room"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

router = DefaultRouter()
router.register("api/teacher", TeacherViewSet, basename="api-teacher")
router.register("api/student", StudentViewSet, basename="api-student")
router.register("api/courses", CourseViewSet, basename="api-courses")
router.register("api/content", course_contentViewSet, basename="api-content")
urlpatterns += router.urls