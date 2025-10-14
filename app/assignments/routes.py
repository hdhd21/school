from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from . import assignments_bp
from ..extensions import db
from ..models import Assignment, Course, Enrollment, Submission, Role, Lesson
from ..services.question_generator import generate_questions_from_text


def user_is_teacher() -> bool:
    return getattr(current_user, 'role', None) == Role.TEACHER


@assignments_bp.route('/course/<int:course_id>')
@login_required
def list_assignments(course_id):
    course = Course.query.get_or_404(course_id)
    assignments = Assignment.query.filter_by(course_id=course.id).all()
    return render_template('assignments/list.html', course=course, assignments=assignments)


@assignments_bp.route('/course/<int:course_id>/create', methods=['GET', 'POST'])
@login_required
def create_assignment(course_id):
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(url_for('assignments.list_assignments', course_id=course_id))

    course = Course.query.get_or_404(course_id)

    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        lesson_id = request.form.get('lesson_id') or None
        if lesson_id == '':
            lesson_id = None
        assignment = Assignment(course_id=course.id, lesson_id=lesson_id, title=title, description=description)
        db.session.add(assignment)
        db.session.commit()
        flash('تم إنشاء الواجب', 'success')
        return redirect(url_for('assignments.list_assignments', course_id=course.id))

    return render_template('assignments/create.html', course=course, lessons=Lesson.query.filter_by(course_id=course.id).all(), selected_lesson_id=None)


@assignments_bp.route('/lesson/<int:lesson_id>/create', methods=['GET', 'POST'])
@login_required
def create_assignment_for_lesson(lesson_id):
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(url_for('dashboard.home'))

    lesson = Lesson.query.get_or_404(lesson_id)
    course = lesson.course

    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        assignment = Assignment(course_id=course.id, lesson_id=lesson.id, title=title, description=description)
        db.session.add(assignment)
        db.session.commit()
        flash('تم إنشاء الواجب للدرس', 'success')
        return redirect(url_for('lessons.lesson_detail', lesson_id=lesson.id))

    return render_template('assignments/create.html', course=course, lessons=[lesson], selected_lesson_id=lesson.id)


@assignments_bp.route('/<int:assignment_id>', methods=['GET', 'POST'])
@login_required
def assignment_detail(assignment_id):
    assignment = Assignment.query.get_or_404(assignment_id)
    course = assignment.course

    if request.method == 'POST' and getattr(current_user, 'role', None) == Role.STUDENT:
        content = request.form.get('content')
        submission = Submission(assignment_id=assignment.id, student_id=current_user.id, content=content)
        db.session.add(submission)
        db.session.commit()
        flash('تم إرسال الحل', 'success')
        return redirect(url_for('assignments.assignment_detail', assignment_id=assignment.id))

    submissions = []
    if user_is_teacher():
        submissions = Submission.query.filter_by(assignment_id=assignment.id).all()

    return render_template('assignments/detail.html', assignment=assignment, course=course, submissions=submissions)


@assignments_bp.route('/generate-from-lesson/<int:lesson_id>', methods=['POST'])
@login_required
def generate_assignment_from_lesson(lesson_id):
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(url_for('lessons.lesson_detail', lesson_id=lesson_id))

    lesson = Lesson.query.get_or_404(lesson_id)
    text = lesson.body or ''
    if not text:
        flash('لا يوجد نص في الدرس لتوليد الأسئلة', 'warning')
        return redirect(url_for('lessons.lesson_detail', lesson_id=lesson.id))

    tf, mcq = generate_questions_from_text(text, max_tf=5, max_mcq=5)
    # Build description with simple markdown-like text
    lines = []
    if tf:
        lines.append('أسئلة صواب/خطأ:')
        for i, (q, answer) in enumerate(tf, 1):
            lines.append(f"{i}. {q} (الإجابة: {'صواب' if answer else 'خطأ'})")
        lines.append('')
    if mcq:
        lines.append('أسئلة اختيار من متعدد:')
        for i, (q, options, correct_idx) in enumerate(mcq, 1):
            lines.append(f"{i}. {q}")
            for j, opt in enumerate(options):
                marker = '*' if j == correct_idx else '-'
                lines.append(f"   {marker} {opt}")
            lines.append('')

    description = "\n".join(lines) if lines else 'لم يتم توليد أسئلة'
    assignment = Assignment(course_id=lesson.course_id, lesson_id=lesson.id, title=f"واجب تلقائي: {lesson.title}", description=description)
    db.session.add(assignment)
    db.session.commit()
    flash('تم إنشاء واجب تلقائي من الدرس', 'success')
    return redirect(url_for('assignments.assignment_detail', assignment_id=assignment.id))


@assignments_bp.route('/submission/<int:submission_id>/grade', methods=['POST'])
@login_required
def grade_submission(submission_id):
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(request.referrer or url_for('dashboard.home'))

    grade = request.form.get('grade', type=float)
    submission = Submission.query.get_or_404(submission_id)
    submission.grade = grade
    db.session.commit()
    flash('تم تقييم الحل', 'success')
    return redirect(url_for('assignments.assignment_detail', assignment_id=submission.assignment_id))
