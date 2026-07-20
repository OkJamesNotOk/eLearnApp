from django.db.models.signals import pre_save, post_save, post_delete
from django.dispatch import receiver
from .models import Teacher, Student, Content_submission, Course_Student, Notification, course_content

# when submitting new file, replace the old submission and remove it
@receiver(pre_save, sender=Content_submission)
def replace_submission_file(sender, instance, **kwargs):
    if not instance.pk:
        return
    
    old = Content_submission.objects.get(pk=instance.pk)

    if old.submission_file and old.submission_file != instance.submission_file:
        old.submission_file.delete(save=False)

# remove sumitted file
@receiver(post_delete, sender=Content_submission)
def delete_submission_file(sender, instance, **kwargs):
    if instance.submission_file:
        instance.submission_file.delete(save=False)

# remove profile picture when a new one is added
@receiver(pre_save, sender=Teacher)
@receiver(pre_save, sender=Student)
def replace_profile_picture(sender, instance, **kwargs):
    if not instance.pk:
        return
    
    old = sender.objects.get(pk=instance.pk)
    if old.profile_picture and old.profile_picture != instance.profile_picture:
        old.profile_picture.delete(save=False)

# remove profile picture file 
@receiver(post_delete, sender=Teacher)
@receiver(post_delete, sender=Student)
def delete_profile_pic(sender, instance, **kwargs):
    if instance.profile_picture:
        instance.profile_picture.delete(save=False)

# teacher notification when new students are enrolled
@receiver(post_save, sender=Course_Student)
def notify_teacher_on_enrolment(sender, instance, created, **kwargs):
    if not created:
        return
    course = instance.course
    student = instance.student
    teacher_user = course.teacher.user_profile.user

    Notification.objects.create(
        user=teacher_user,
        message=student.display_name + " enrolled in " + course.title + "."
    )

# student notification when new content is added to enrolled course
@receiver(post_save, sender=course_content)
def notify_students_new_content(sender, instance, created, **kwargs):
    if not created:
        return
    
    course = instance.course
    students = course.students.all()
    notifs = []
    for s in students:
        student_user = s.user_profile.user
        notifs.append(
            Notification(
                user=student_user,
                message="New Content added in" + course.title + ":" + instance.title + "."
            )
        )

    Notification.objects.bulk_create(notifs)

# student notification when teacher remove them from course
@receiver(post_delete, sender=Course_Student)
def notify_student_on_remove(sender, instance, **kwargs):
    course = instance.course
    student = instance.student
    student_user = student.user_profile.user

    Notification.objects.create(
        user=student_user,
        message="You have been removed from the course: " + course.title + "."
    )

# remove old content attachment when teacher upload new one
@receiver(pre_save, sender=course_content)
def replace_content_attachment(sender, instance, **kwargs):
    if not instance.pk:
        return
    old = course_content.objects.get(pk=instance.pk)
    if old.attachment and old.attachment != instance.attachment:
        old.attachment.delete(save=False)

# remove content attachment file when content is deleted
@receiver(post_delete, sender=course_content)
def delete_content_attachment(sender, instance, **kwargs):
    if instance.attachment:
        instance.attachment.delete(save=False)