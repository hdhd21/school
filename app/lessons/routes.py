from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from . import lessons_bp
from ..extensions import db
from ..models import Course, Lesson, Role


def user_is_teacher() -> bool:
    return getattr(current_user, 'role', None) == Role.TEACHER


@lessons_bp.route('/course/<int:course_id>')
@login_required
def list_lessons(course_id):
    course = Course.query.get_or_404(course_id)
    lessons = Lesson.query.filter_by(course_id=course.id).order_by(Lesson.order_index.asc().nullslast(), Lesson.id.asc()).all()
    return render_template('lessons/list.html', course=course, lessons=lessons)


@lessons_bp.route('/course/<int:course_id>/create', methods=['GET', 'POST'])
@login_required
def create_lesson(course_id):
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(url_for('lessons.list_lessons', course_id=course_id))

    course = Course.query.get_or_404(course_id)

    if request.method == 'POST':
        title = request.form.get('title')
        body = request.form.get('body')
        order_index = request.form.get('order_index', type=int)
        lesson = Lesson(course_id=course.id, title=title, body=body, order_index=order_index)
        db.session.add(lesson)
        db.session.commit()
        flash('تم إنشاء الدرس', 'success')
        return redirect(url_for('lessons.list_lessons', course_id=course.id))

    return render_template('lessons/create.html', course=course)


@lessons_bp.route('/<int:lesson_id>')
@login_required
def lesson_detail(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    course = lesson.course
    return render_template('lessons/detail.html', lesson=lesson, course=course)
