from django.shortcuts import render, get_object_or_404
from django.http import HttpResponseRedirect, HttpResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from datetime import datetime
from .models import *
from .forms import *
from django.db import transaction
from django.shortcuts import redirect
from django.http import Http404
from django.contrib import messages
from django.utils import timezone

def _get_role_profile(user):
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
        raise Http404("Invalid role")

    return role, role_obj
# return course obj using id
def _get_course(course_id):
    return get_object_or_404(Course, id=course_id)

# return content using id
def _get_content(content_id):
    return get_object_or_404(course_content, id=content_id)

# return unread notifications
def _unread_notif(user):
    return Notification.objects.filter(user=user, is_read=False).order_by("-created_at")
# return all notifications
def _all_notif(user):
    return Notification.objects.filter(user=user).order_by("-created_at")
# require login to access 
@login_required
def home(request):
    user = request.user

    role, role_obj = _get_role_profile(user)
    notif = _unread_notif(user)
    all_notif = _all_notif(user)
    # show profile info
    data = {
        "user": user, 
        "username": role_obj.display_name,
        "role": role,
        "profile": role_obj,
        "notif": notif,
        "all_notif": all_notif
    }
    if role == "Teacher":
        # list courses taught by teacher
        courses = role_obj.courses_taught.all().order_by("title")
        data["courses_taught"] = courses
    elif role == "Student":
        # list courses enrolled by Student
        courses = role_obj.courses_enrolled.all().order_by("title")
        data["courses_enrolled"] = courses
    return render(
        request, "pages/home.html", data
    )

# account registration view
def register(request):
    registered = False
    # check if reuest is POST, if not return empty form
    if request.method != "POST":
        # make an empty form 
        user_form = UserRegisterForm()
        role_form = RoleForm()

        return render(
            request, "pages/register.html",
            {
                "user_form": user_form,
                "role_form": role_form,
                "registered": registered
            }
        )

    # request is POST, process form data
    user_form = UserRegisterForm(data = request.POST)
    role_form = RoleForm(data = request.POST)

    # check if both forms are valid, return empty form if not valid
    if not (user_form.is_valid() and role_form.is_valid()):

        return render(
            request, "pages/register.html",
            {
                "user_form": user_form,
                "role_form": role_form,
                "registered": registered
            }
        )

    # save user data if forms are valid
    with transaction.atomic():
        user = user_form.save(commit=False)
        user.set_password(user.password)
        user.save()

        # save to Profle
        profile = role_form.save(commit = False)
        profile.user = user
        profile.save()

        user_role = profile.role
        display_name = f"{user.first_name} {user.last_name}".strip() or user.username
        if user_role == "Teacher":
            Teacher.objects.create(
                user_profile = profile,
                display_name = display_name
            )
        elif user_role == "Student":
            Student.objects.create(
                user_profile = profile,
                display_name = display_name
            )
    return redirect("/accounts/login")


# account login view
def loginUser(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(username=username, password=password)

        if user:
            if user.is_active:
                login(request, user)
                return HttpResponseRedirect("/")
            else:
                mssage = "Your account is not active."
                return render(request, "pages/login.html", {"message": mssage})
        else:
            # login fail
            mssage = "Invalid login details, please try again"
            return render(request, "pages/login.html", {"message": mssage})
    # fall back to login page if not POST request
    else:
        return render(request, "pages/login.html")
    
@login_required
def logoutUser(request):
    logout(request)
    return HttpResponseRedirect("/")

def _update_profile(request, input_role, form_class, template):
    user = request.user
    role, role_obj = _get_role_profile(user)    
    all_notif = _all_notif(user)
    if role != input_role:
        return HttpResponse("Unauthorized", status=401)

    if request.method == "POST":
        form = form_class(request.POST, request.FILES, instance = role_obj)

        if form.is_valid():
            instance  = form.save(commit = False)
            instance.last_update = datetime.now()
            instance.save()
            
            return redirect("home")
    else:
        form = form_class(instance = role_obj)
    
    last_update = role_obj.last_update or "Never, please update your profile"
    return render(
        request, template,
        {
            "user": user,
            "role": role,
            "form": form,
            "last_update": last_update,
            "profile": role_obj,
            "all_notif": all_notif
        }
    )

@login_required
def student_prof(request):
    template = "pages/profile_student.html"
    return _update_profile(request, "Student", StudentForm, template)

@login_required
def teacher_prof(request):
    template = "pages/profile_teach.html"
    return _update_profile(request, "Teacher", TeacherForm, template)

# web socket chat 
# select a chat room based on courses taught or enrolled
@login_required
def chat(request):
    # get user info
    user = request.user

    role, role_obj = _get_role_profile(user)
    # create a list of room names based on courses taught or enrolled
    if role == "Teacher":
        courses = role_obj.courses_taught.all()
    elif role == "Student":
        courses = role_obj.courses_enrolled.all()
    else:
        # invalid role, return unauthorized response
        return HttpResponse("Unauthorized", status=401)

    rooms = list(courses.values_list("id", "title"))

    all_notif = _all_notif(user)
    return render(
        request, "web_socket/chat.html",
        {
            "user": user,
            "role": role,
            "rooms": rooms,
            "profile": role_obj,
            "all_notif": all_notif
        }
    )

@login_required
def chat_room(request, course_id):
    # user info
    user = request.user
    role, role_obj = _get_role_profile(user)

    all_notif = _all_notif(user)
    if course_id == "-1":
        return render(
            request, "web_socket/chat_room.html",
            {
                "user": user,
                "role": role,
                "course_id": course_id,
                "name": "General",
                "profile": role_obj,
            "all_notif": all_notif
            }
        )
    
    course = _get_course(course_id)
    # permission check:
    if role == "Teacher":
        if course.teacher_id != role_obj.id:
            return HttpResponse("Unauthorized", status=401)
    elif role == "Student":
        if not course.students.filter(id=role_obj.id).exists():
            return HttpResponse("Unauthorized", status=401)
    else:
        return HttpResponse("Unauthorized", status=401)
    
    return render(
        request, "web_socket/chat_room.html",
        {
            "user": user,
            "role": role,
            "course_id": course.id,
            "name": course.title,
            "profile": role_obj,
            "all_notif": all_notif
        }
    )

@login_required
def enroll_page(request):
    user = request.user
    role, role_obj = _get_role_profile(user)
    if role != "Student":
        return HttpResponse("Unauthorized", status=401)
    
    student = role_obj
    enrolled_courses = student.courses_enrolled.all()
    courses = Course.objects.exclude(id__in=enrolled_courses.values_list("id", flat=True))
    
    all_notif = _all_notif(user)
    return render(
        request,
        "pages/enroll.html",
        {
            "user": user,
            "role": role,
            "courses": courses,
            "enrolled_courses": enrolled_courses,
            "profile": role_obj,
            "all_notif": all_notif
        },
    )

@login_required
def enroll_course(request, course_id):
    user = request.user
    role, role_obj = _get_role_profile(user)

    if role != "Student":
        return HttpResponse("Unauthorized", status=401)

    if request.method != "POST":
        return HttpResponse("Method not allowed", status=405)

    student = role_obj
    course = _get_course(course_id)

    # create enrollment if not already enrolled
    Course_Student.objects.get_or_create(course=course, student=student)

    return redirect("enroll")

@login_required
def create_course(request):
    user = request.user
    role, role_obj = _get_role_profile(user)
    all_notif = _all_notif(user)

    # only allow teachers to create courses
    if role != "Teacher":
        return HttpResponse("Unauthorized", status=401)
    
    if request.method != "POST":
        form = CourseForm()
    else:        
        form = CourseForm(request.POST)
        if form.is_valid():
            course = form.save(commit=False)
            course.teacher = role_obj
            course.save()
            return redirect("home")
    
    return render(
        request,
        "pages/create_course.html",
        {
            "form": form,
            "role": role,
            "profile": role_obj,
            "all_notif": all_notif
        }
    )

@login_required
def course_detail(request, course_id):
    user = request.user
    role, role_obj = _get_role_profile(user)
    all_notif = _all_notif(user)
    
    course = _get_course(course_id)

    if role != "Teacher" and role != "Student":
        return HttpResponse("Unauthorized", status=401)
    
    enrolled_count = course.students.count()
    owner_teacher = course.teacher
    contents = course.contents.all().order_by("order")
    data = {
        "course": course,
        "role": role,
        "owner_teacher": owner_teacher,
        "enrolled_count": enrolled_count,
        "contents": contents,
        "profile": role_obj,
        "all_notif": all_notif
    }

    # when course is viewd by student, show if user is enrolled in the course
    if role == "Student":
        is_enrolled = Course_Student.objects.filter(course=course, student=role_obj).exists()
        data["is_enrolled"] = is_enrolled

        # show submission status for each content if user is enrolled
        data["submitted_content_ids"] = set()
        if is_enrolled:
            submitted_ids = set(
                Content_submission.objects
                .filter(student=role_obj, content__course=course)
                .values_list("content_id", flat=True)
            )
            data["submitted_content_ids"] = submitted_ids
            now = timezone.now()
            data["now"] = now
        
        feedback_obj = Course_feedback.objects.filter(course=course, student=role_obj).first()
        form = CourseFeedbackForm(instance=feedback_obj)
        if request.method == "POST" and request.POST.get("action") == "course_feedback":
            form = CourseFeedbackForm(request.POST, instance=feedback_obj)
            if form.is_valid():
                fb = form.save(commit=False)
                fb.course = course
                fb.student = role_obj
                fb.save()
                return redirect("course_detail", course_id=course.id)
        data["feedback_form"] = form
        data["feedback_obj"] = feedback_obj

    # when course is view by a teacher, show list of enrolled students if they own the course
    elif role == "Teacher":
        data["enrolled_students"]= Student.objects.none()
        data["is_owner"] = (course.teacher == role_obj)
        if data["is_owner"]:
            enrolled_students = course.students.all().order_by("display_name")
            data["enrolled_students"] = enrolled_students
            # show feedback from enrolled students
            feedback_qs = Course_feedback.objects.filter(course=course, student__in=enrolled_students)
            feedback_map = {fb.student_id: fb for fb in feedback_qs}
            data["feedback_map"] = [(s, feedback_map.get(s.id)) for s in enrolled_students]

    return render(
        request, "pages/course_detail.html", data
    )

@login_required
def course_edit(request, course_id):
    user = request.user
    role, role_obj = _get_role_profile(user)
    course = _get_course(course_id)
    all_notif = _all_notif(user)

    # only allow course owner to edit
    if role != "Teacher" or course.teacher != role_obj:
        return HttpResponse("Unauthorized", status=401)
    
    contents = course.contents.all().order_by("order")
    # handles form submission when teachers edit a course
    if request.method == "POST":
        form = CourseForm(request.POST, instance=course)

        if form.is_valid():
            form.save()
            # redirect to course detail after sucessful POST
            return redirect("course_detail", course_id=course.id)
    else:
        form = CourseForm(instance=course)
    # render page for GET requests
    return render(
        request,
        "pages/course_edit.html",
        {
            "role": role,
            "form": form,
            "course": course,
            "contents": contents,
            "profile": role_obj,
            "all_notif": all_notif
        }
    )

@login_required
def content_add(request, course_id):
    user = request.user
    role, role_obj = _get_role_profile(user)
    course = _get_course(course_id)
    all_notif = _all_notif(user)
    # Only course owner can add content
    if role != "Teacher" or course.teacher != role_obj:
        return HttpResponse("Unauthorized", status=401)
    
    form = CourseContentForm()
    if request.method == "POST":
        form = CourseContentForm(request.POST, request.FILES)
        if form.is_valid():
            content = form.save(commit=False)
            content.course = course
            content.save()
            return redirect("course_edit", course_id=course.id)

    return render(
        request, "pages/content_form.html", 
        {                    
            "role": role,
            "form": form,
            "course": course,
            "profile": role_obj,
            "all_notif": all_notif
        })

@login_required
def content_edit(request, content_id):
    user = request.user
    role, role_obj = _get_role_profile(user)
    all_notif = _all_notif(user)

    content = _get_content(content_id)
    course = content.course

    # only allow teacher who owns this course to edit content
    if role != "Teacher" or course.teacher != role_obj:
        return HttpResponse("Unauthorized", status=401)
    
    form = CourseContentForm(instance=content)
    if request.method == "POST":
        form = CourseContentForm(request.POST, request.FILES, instance=content)
        if form.is_valid():
            form.save()
            return redirect("course_edit", course_id=course.id)
    return render(
        request, "pages/content_form.html",
        {
            "form": form,
            "course": course,
            "content": content,
            "mode": "edit",
            "role": role,
            "profile": role_obj,
            "all_notif": all_notif
        },
    )

@login_required
def content_delete(request, content_id):
    user = request.user
    role, role_obj = _get_role_profile(user)
    content = _get_content(content_id)
    course = content.course

    # only allow teacher who owns this course to delete the content
    if role != "Teacher" or course.teacher != role_obj:
        return HttpResponse("Unauthorized", status=401)
    
    if request.method == "POST":
        content.delete()
        return redirect("course_edit", course_id=course.id)
    
    return HttpResponse("Method not allowed", status=405)

@login_required
def content_view(request, content_id):
    user = request.user
    role, role_obj = _get_role_profile(user)
    all_notif = _all_notif(user)

    content = _get_content(content_id)
    course = content.course

    # only allow teacher and students to view the item content 
    if role != "Teacher" and role != "Student":
        return HttpResponse("Unauthorized", status=401)
    return render(
        request, "pages/content_view.html",
        {
            "course": course,
            "content": content,
            "role": role,
            "profile": role_obj,
            "all_notif": all_notif
        },
    )

@login_required
def content_submit(request, content_id):
    user = request.user
    role, role_obj = _get_role_profile(user)
    content = _get_content(content_id)
    course = content.course
    all_notif = _all_notif(user)

    # Only enrolled students can submit
    if role != "Student":
        return HttpResponse("Unauthorized", status=401)
    
    if not course.students.filter(id=role_obj.id).exists():
        return HttpResponse("Unauthorized", status=401)
    # check for existing submission
    submission = Content_submission.objects.filter(content=content, student=role_obj).first()

    form = ContentSubmissionForm(instance=submission)
    if request.method == "POST":
        form = ContentSubmissionForm(request.POST, request.FILES, instance=submission)
        if form.is_valid():
            sub = form.save(commit=False)
            sub.content = content
            sub.student = role_obj
            sub.save()
            return redirect("content_view", content_id=content.id)
        
    return render(
        request,
        "pages/content_submit.html",
        {
            "role": role,
            "content": content,
            "course": course,
            "form": form,
            "submission": submission,
            "profile": role_obj,
            "all_notif": all_notif
        },
    )

@login_required
def content_submissions(request, content_id):
    user = request.user
    role, role_obj = _get_role_profile(user)
    content = _get_content(content_id)
    course = content.course
    all_notif = _all_notif(user)

    # Only the course owner teacher can view submissions
    if role != "Teacher" or course.teacher != role_obj:
        return HttpResponse("Unauthorized", status=401)
    
    # retrive submissions made for this content
    submissions = content.submissions.select_related("student").order_by("student__display_name", "-id")
    return render(
        request,
        "pages/content_submissions.html",
        {
            "role": role,
            "course": course,
            "content": content,
            "submissions": submissions,
            "profile": role_obj,
            "all_notif": all_notif
        },
    )

@login_required
def course_manage(request):
    user = request.user
    role, role_obj = _get_role_profile(user)
    all_notif = _all_notif(user)

    # only allow teacher to view the courses 
    if role != "Teacher":
        return HttpResponse("Unauthorized", status=401)
    
    courses = role_obj.courses_taught.all().order_by("title")
    return render(
        request, "pages/course_manage.html",
        {
            "courses": courses,
            "role": role,
            "profile": role_obj,
            "all_notif": all_notif
        },
    )

@login_required
def course_delete(request, course_id):
    user = request.user
    role, role_obj = _get_role_profile(user)
    course = _get_course(course_id)

    # Only the owner teacher can delete the course
    if role != "Teacher" or course.teacher != role_obj:
        return HttpResponse("Unauthorized", status=401)
    
    if request.method != "POST":
        return HttpResponse("Method not allowed", status=405)

    course.delete()

    return redirect("course_manage")

# page showing available API links
@login_required
def api_links(request):
    user = request.user
    role, role_obj = _get_role_profile(user)
    all_notif = _all_notif(user)
    return render(request, "pages/api.html", {
        "role": role,
        "profile": role_obj,
        "all_notif": all_notif
    })

@login_required
def user_search(request):
    user = request.user
    role, role_obj = _get_role_profile(user)
    all_notif = _all_notif(user)

    if role != "Teacher":
        return HttpResponse("Unauthorized", status=401)
    
    form = UserSearchForm(request.GET)
    q = ""
    teachers = Teacher.objects.none()
    students = Student.objects.none()
    if form.is_valid():
        q = (form.cleaned_data.get("q") or "").strip()
        if q:
            # search by display_name OR username
            teachers = Teacher.objects.filter(
                models.Q(display_name__icontains=q) |
                models.Q(user_profile__user__username__icontains=q)
            ).order_by("display_name")

            students = Student.objects.filter(
                models.Q(display_name__icontains=q) |
                models.Q(user_profile__user__username__icontains=q)
            ).order_by("display_name")

    return render(request, "pages/user_search.html", {
        "role": role,
        "profile": role_obj,
        "form": form,
        "q": q,
        "teachers": teachers,
        "students": students,
        "all_notif": all_notif
    })


@login_required
def user_detail(request, role, pk):
    user = request.user
    current_role , role_obj = _get_role_profile(user)
    all_notif = _all_notif(user)
    if current_role  != "Teacher":
        return HttpResponse("Unauthorized", status=401)
    if role == "Teacher":
        target = get_object_or_404(Teacher, pk=pk)
    elif role == "Student":
        target = get_object_or_404(Student, pk=pk)
    else:        
        raise Http404("Invalid role")
    return render(request, "pages/user_detail.html", {
        "role": current_role ,
        "profile": role_obj,
        "target": target,
        "target_role": role,
        "all_notif": all_notif
    })

@login_required
def dismiss_notif(request, notif_id):
    notif = get_object_or_404(Notification, id=notif_id)

    if notif.user != request.user:
        return HttpResponse("Unauthorized", status=401)

    notif.is_read = True
    notif.save()

    return redirect("home")

@login_required
def remove_student(request, course_id, student_id):
    user = request.user
    role, role_obj = _get_role_profile(user)
    if request.method != "POST":
        return HttpResponse("Method not allowed", status=405)

    # only teachers can remove students
    if role != "Teacher":
        return HttpResponse("Unauthorized", status=401)
    course = _get_course(course_id)

    # only owner can remove enrolled students
    if course.teacher != role_obj:
        return HttpResponse("Unauthorized", status=401)
    
    # remove student enrolment from course
    Course_Student.objects.filter(course=course, student_id=student_id).delete()
    messages.success(request, "Student removed from course.")
    return redirect("course_detail", course_id=course.id)