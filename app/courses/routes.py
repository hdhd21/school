from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from . import courses_bp
from ..extensions import db
from ..models import Course, Enrollment, Role


def user_is_teacher() -> bool:
    return getattr(current_user, 'role', None) == Role.TEACHER


@courses_bp.route('/')
@login_required
def list_courses():
    courses = Course.query.all()
    return render_template('courses/list.html', courses=courses)


@courses_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_course():
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(url_for('courses.list_courses'))

    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        course = Course(title=title, description=description, teacher_id=current_user.id)
        db.session.add(course)
        db.session.commit()
        flash('تم إنشاء المقرر الدراسي', 'success')
        return redirect(url_for('courses.list_courses'))

    return render_template('courses/create.html')


@courses_bp.route('/<int:course_id>')
@login_required
def course_detail(course_id):
    course = Course.query.get_or_404(course_id)
    enrolled = False
    if getattr(current_user, 'id', None):
        enrolled = Enrollment.query.filter_by(course_id=course.id, user_id=current_user.id).first() is not None
    return render_template('courses/detail.html', course=course, enrolled=enrolled)


@courses_bp.route('/<int:course_id>/enroll', methods=['POST'])
@login_required
def enroll(course_id):
    course = Course.query.get_or_404(course_id)
    if Enrollment.query.filter_by(course_id=course.id, user_id=current_user.id).first():
        flash('أنت مسجل بالفعل في هذا المقرر', 'info')
        return redirect(url_for('courses.course_detail', course_id=course.id))
    enrollment = Enrollment(course_id=course.id, user_id=current_user.id)
    db.session.add(enrollment)
    db.session.commit()
    flash('تم التسجيل في المقرر', 'success')
    return redirect(url_for('courses.course_detail', course_id=course.id))
