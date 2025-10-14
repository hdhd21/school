from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from . import assignments_bp
from ..extensions import db
from ..models import (
    Assignment,
    Course,
    Enrollment,
    Submission,
    Role,
    Lesson,
    Question,
    Choice,
    SubmissionAnswer,
)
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
    # Sort questions with None order_index last, then by id
    questions_sorted = sorted(
        list(assignment.questions),
        key=lambda q: (q.order_index is None, q.order_index or 0, q.id),
    )

    if request.method == 'POST' and getattr(current_user, 'role', None) == Role.STUDENT:
        if assignment.questions:
            submission = Submission(assignment_id=assignment.id, student_id=current_user.id)
            db.session.add(submission)
            db.session.flush()  # to get submission.id

            num_correct = 0
            total = 0
            for q in assignment.questions:
                total += 1
                choice_id = request.form.get(f'q-{q.id}', type=int)
                if not choice_id:
                    continue
                choice = Choice.query.filter_by(id=choice_id, question_id=q.id).first()
                if not choice:
                    continue
                is_correct = bool(choice.is_correct)
                if is_correct:
                    num_correct += 1
                db.session.add(SubmissionAnswer(
                    submission_id=submission.id,
                    question_id=q.id,
                    choice_id=choice.id,
                    is_correct=is_correct,
                ))
            # simple percentage grade
            submission.grade = (num_correct / total * 100.0) if total > 0 else None
            db.session.commit()
            flash('تم إرسال الإجابات', 'success')
        else:
            content = request.form.get('content')
            submission = Submission(assignment_id=assignment.id, student_id=current_user.id, content=content)
            db.session.add(submission)
            db.session.commit()
            flash('تم إرسال الحل', 'success')
        return redirect(url_for('assignments.assignment_detail', assignment_id=assignment.id))

    submissions = []
    submission_scores = {}
    if user_is_teacher():
        submissions = Submission.query.filter_by(assignment_id=assignment.id).all()
        for s in submissions:
            if s.answers:
                correct = sum(1 for a in s.answers if a.is_correct)
                total = len(assignment.questions)
                submission_scores[s.id] = (correct, total)

    return render_template(
        'assignments/detail.html',
        assignment=assignment,
        course=course,
        submissions=submissions,
        submission_scores=submission_scores,
        questions_sorted=questions_sorted,
    )


# ============ Questions Management (Teachers only) ============

@assignments_bp.route('/<int:assignment_id>/questions')
@login_required
def manage_questions(assignment_id: int):
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(url_for('assignments.assignment_detail', assignment_id=assignment_id))
    assignment = Assignment.query.get_or_404(assignment_id)
    questions_sorted = sorted(
        list(assignment.questions),
        key=lambda q: (q.order_index is None, q.order_index or 0, q.id),
    )
    return render_template('assignments/questions.html', assignment=assignment, questions_sorted=questions_sorted)


@assignments_bp.route('/<int:assignment_id>/questions/create', methods=['POST'])
@login_required
def create_question(assignment_id: int):
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(url_for('assignments.assignment_detail', assignment_id=assignment_id))
    assignment = Assignment.query.get_or_404(assignment_id)
    text = request.form.get('text', '').strip()
    qtype = request.form.get('qtype', 'mcq')
    order_index = request.form.get('order_index', type=int)
    if not text:
        flash('النص مطلوب', 'warning')
        return redirect(url_for('assignments.manage_questions', assignment_id=assignment.id))
    q = Question(assignment_id=assignment.id, text=text, qtype=qtype, order_index=order_index)
    db.session.add(q)
    db.session.flush()

    if qtype == 'tf':
        true_correct = request.form.get('tf_correct', 'true') == 'true'
        db.session.add(Choice(question_id=q.id, text='صواب', is_correct=true_correct))
        db.session.add(Choice(question_id=q.id, text='خطأ', is_correct=not true_correct))
    else:
        # mcq: optional initial choices via textarea
        choices_text = request.form.get('choices', '').strip()
        if choices_text:
            for idx, line in enumerate(choices_text.splitlines()):
                line = line.strip()
                if not line:
                    continue
                is_correct = (idx == 0)  # first option correct by default
                db.session.add(Choice(question_id=q.id, text=line, is_correct=is_correct))

    db.session.commit()
    flash('تم إنشاء السؤال', 'success')
    return redirect(url_for('assignments.manage_questions', assignment_id=assignment.id))


@assignments_bp.route('/<int:assignment_id>/questions/<int:question_id>/update', methods=['POST'])
@login_required
def update_question(assignment_id: int, question_id: int):
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(url_for('assignments.assignment_detail', assignment_id=assignment_id))
    q = Question.query.get_or_404(question_id)
    if q.assignment_id != assignment_id:
        flash('السؤال غير تابع لهذا الواجب', 'warning')
        return redirect(url_for('assignments.manage_questions', assignment_id=assignment_id))
    q.text = request.form.get('text', q.text)
    qtype = request.form.get('qtype')
    if qtype in ('mcq', 'tf'):
        q.qtype = qtype
    q.order_index = request.form.get('order_index', type=int)
    db.session.commit()
    flash('تم تحديث السؤال', 'success')
    return redirect(url_for('assignments.manage_questions', assignment_id=assignment_id))


@assignments_bp.route('/<int:assignment_id>/questions/<int:question_id>/delete', methods=['POST'])
@login_required
def delete_question(assignment_id: int, question_id: int):
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(url_for('assignments.assignment_detail', assignment_id=assignment_id))
    q = Question.query.get_or_404(question_id)
    if q.assignment_id != assignment_id:
        flash('السؤال غير تابع لهذا الواجب', 'warning')
        return redirect(url_for('assignments.manage_questions', assignment_id=assignment_id))
    # delete choices first
    for c in list(q.choices):
        db.session.delete(c)
    db.session.delete(q)
    db.session.commit()
    flash('تم حذف السؤال', 'success')
    return redirect(url_for('assignments.manage_questions', assignment_id=assignment_id))


@assignments_bp.route('/<int:assignment_id>/questions/<int:question_id>/choices/add', methods=['POST'])
@login_required
def add_choice(assignment_id: int, question_id: int):
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(url_for('assignments.assignment_detail', assignment_id=assignment_id))
    q = Question.query.get_or_404(question_id)
    if q.assignment_id != assignment_id:
        flash('السؤال غير تابع لهذا الواجب', 'warning')
        return redirect(url_for('assignments.manage_questions', assignment_id=assignment_id))
    text = request.form.get('text', '').strip()
    is_correct = bool(request.form.get('is_correct'))
    if not text:
        flash('نص الخيار مطلوب', 'warning')
        return redirect(url_for('assignments.manage_questions', assignment_id=assignment_id))
    # If MCQ and marking this correct, optionally unset others (single-correct behavior)
    if q.qtype == 'mcq' and is_correct:
        for c in q.choices:
            c.is_correct = False
    db.session.add(Choice(question_id=q.id, text=text, is_correct=is_correct))
    db.session.commit()
    flash('تم إضافة خيار', 'success')
    return redirect(url_for('assignments.manage_questions', assignment_id=assignment_id))


@assignments_bp.route('/<int:assignment_id>/choices/<int:choice_id>/delete', methods=['POST'])
@login_required
def delete_choice(assignment_id: int, choice_id: int):
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(url_for('assignments.assignment_detail', assignment_id=assignment_id))
    choice = Choice.query.get_or_404(choice_id)
    if choice.question.assignment_id != assignment_id:
        flash('الخيار غير تابع لهذا الواجب', 'warning')
        return redirect(url_for('assignments.manage_questions', assignment_id=assignment_id))
    db.session.delete(choice)
    db.session.commit()
    flash('تم حذف الخيار', 'success')
    return redirect(url_for('assignments.manage_questions', assignment_id=assignment_id))


@assignments_bp.route('/<int:assignment_id>/choices/<int:choice_id>/toggle', methods=['POST'])
@login_required
def toggle_choice_correct(assignment_id: int, choice_id: int):
    if not user_is_teacher():
        flash('صلاحيات غير كافية', 'warning')
        return redirect(url_for('assignments.assignment_detail', assignment_id=assignment_id))
    choice = Choice.query.get_or_404(choice_id)
    if choice.question.assignment_id != assignment_id:
        flash('الخيار غير تابع لهذا الواجب', 'warning')
        return redirect(url_for('assignments.manage_questions', assignment_id=assignment_id))
    q = choice.question
    if q.qtype == 'mcq' and not choice.is_correct:
        for c in q.choices:
            c.is_correct = False
    choice.is_correct = not choice.is_correct
    db.session.commit()
    flash('تم تحديث الإجابة الصحيحة', 'success')
    return redirect(url_for('assignments.manage_questions', assignment_id=assignment_id))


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

    description = "\n".join(lines) if lines else 'تم توليد واجب تلقائياً من نص الدرس'
    assignment = Assignment(course_id=lesson.course_id, lesson_id=lesson.id, title=f"واجب تلقائي: {lesson.title}", description=description)
    db.session.add(assignment)
    db.session.flush()

    order = 1
    for (q_text, answer) in tf:
        q = Question(assignment_id=assignment.id, text=q_text, qtype='tf', order_index=order)
        db.session.add(q)
        db.session.flush()
        # True first, False second
        db.session.add(Choice(question_id=q.id, text='صواب', is_correct=bool(answer)))
        db.session.add(Choice(question_id=q.id, text='خطأ', is_correct=not bool(answer)))
        order += 1

    for (q_text, options, correct_idx) in mcq:
        q = Question(assignment_id=assignment.id, text=q_text, qtype='mcq', order_index=order)
        db.session.add(q)
        db.session.flush()
        for idx, opt in enumerate(options):
            db.session.add(Choice(question_id=q.id, text=opt, is_correct=(idx == correct_idx)))
        order += 1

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
