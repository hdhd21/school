from flask import Blueprint, request, abort
from ..extensions import db
from ..models import Submission, Assignment, User

bp = Blueprint("submissions", __name__)


def require_role(*allowed_roles: str):
    role = request.headers.get("X-Role", "student").lower()
    if role not in allowed_roles:
        abort(403, description="Forbidden: insufficient role")


@bp.post("/assignments/<int:assignment_id>/submissions")
def create_submission(assignment_id: int):
    role = request.headers.get("X-Role", "student").lower()
    if role not in ("student", "admin"):
        abort(403)

    data = request.get_json(force=True) or {}
    student_id = data.get("student_id")
    if not student_id:
        abort(400, description="student_id is required")

    assignment = db.session.get(Assignment, assignment_id)
    if not assignment:
        abort(404)

    student = db.session.get(User, student_id)
    if not student or student.role != "student":
        abort(400, description="invalid student_id")

    submission = Submission(
        assignment_id=assignment_id,
        student_id=student_id,
        content=data.get("content"),
    )
    db.session.add(submission)
    db.session.commit()
    return {"id": submission.id, "assignment_id": assignment_id, "student_id": student_id}, 201


@bp.get("/assignments/<int:assignment_id>/submissions")
def list_submissions(assignment_id: int):
    require_role("teacher", "admin")
    items = [
        {
            "id": s.id,
            "student_id": s.student_id,
            "submitted_at": s.submitted_at.isoformat(),
            "score": s.score,
        }
        for s in Submission.query.filter_by(assignment_id=assignment_id).all()
    ]
    return {"items": items}


@bp.post("/submissions/<int:submission_id>/grade")
def grade_submission(submission_id: int):
    require_role("teacher", "admin")
    submission = db.session.get(Submission, submission_id)
    if not submission:
        abort(404)
    data = request.get_json(force=True) or {}
    submission.score = data.get("score")
    submission.feedback = data.get("feedback")
    db.session.commit()
    return {"id": submission.id, "score": submission.score}
