from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from . import announcements_bp
from ..extensions import db
from ..models import Course, Role, Announcement


"""Announcement model moved to app.models"""


def user_is_teacher() -> bool:
    return getattr(current_user, 'role', None) in {Role.TEACHER, Role.ADMIN}


@announcements_bp.route('/')
@login_required
def list_announcements():
    # Show global announcements and those for courses the user enrolled in
    from ..models import Enrollment
    query = Announcement.query
    if getattr(current_user, 'role', None) == Role.STUDENT:
        user_course_ids = [e.course_id for e in Enrollment.query.filter_by(user_id=current_user.id).all()]
        announcements = query.filter((Announcement.course_id == None) | (Announcement.course_id.in_(user_course_ids))).order_by(Announcement.id.desc()).all()  # noqa: E711
    else:
        announcements = query.order_by(Announcement.id.desc()).all()
    return render_template('announcements/list.html', announcements=announcements)


@announcements_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_announcement():
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(url_for('announcements.list_announcements'))

    courses = Course.query.all()

    if request.method == 'POST':
        title = request.form.get('title')
        body = request.form.get('body')
        course_id = request.form.get('course_id') or None
        if course_id == '':
            course_id = None
        announcement = Announcement(title=title, body=body, course_id=course_id, created_by_id=current_user.id)
        db.session.add(announcement)
        db.session.commit()
        flash('تم نشر الإعلان', 'success')
        return redirect(url_for('announcements.list_announcements'))

    return render_template('announcements/create.html', courses=courses)
