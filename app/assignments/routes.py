from flask import Blueprint, request, abort
from ..extensions import db
from ..models import Assignment, Lesson

bp = Blueprint("assignments", __name__)


def require_role(*allowed_roles: str):
    role = request.headers.get("X-Role", "student").lower()
    if role not in allowed_roles:
        abort(403, description="Forbidden: insufficient role")


@bp.post("/lessons/<int:lesson_id>/assignments")
def create_assignment(lesson_id: int):
    require_role("teacher", "admin")
    lesson = db.session.get(Lesson, lesson_id)
    if not lesson:
        abort(404, description="lesson not found")

    data = request.get_json(force=True) or {}
    title = data.get("title")
    if not title:
        abort(400, description="title is required")

    assignment = Assignment(
        title=title,
        instructions=data.get("instructions"),
        due_at=data.get("due_at"),
        max_score=data.get("max_score", 100.0),
        lesson_id=lesson_id,
    )
    db.session.add(assignment)
    db.session.commit()
    return {"id": assignment.id, "title": assignment.title, "lesson_id": lesson_id}, 201


@bp.get("/lessons/<int:lesson_id>/assignments")
def list_assignments(lesson_id: int):
    lesson = db.session.get(Lesson, lesson_id)
    if not lesson:
        abort(404)
    items = [
        {
            "id": a.id,
            "title": a.title,
            "due_at": a.due_at.isoformat() if a.due_at else None,
            "max_score": a.max_score,
        }
        for a in lesson.assignments
    ]
    return {"items": items}


@bp.get("/assignments/<int:assignment_id>")
def get_assignment(assignment_id: int):
    assignment = db.session.get(Assignment, assignment_id)
    if not assignment:
        abort(404)
    return {
        "id": assignment.id,
        "title": assignment.title,
        "instructions": assignment.instructions,
        "due_at": assignment.due_at.isoformat() if assignment.due_at else None,
        "max_score": assignment.max_score,
        "lesson_id": assignment.lesson_id,
    }


@bp.patch("/assignments/<int:assignment_id>")
def update_assignment(assignment_id: int):
    require_role("teacher", "admin")
    assignment = db.session.get(Assignment, assignment_id)
    if not assignment:
        abort(404)
    data = request.get_json(force=True) or {}
    for field in ("title", "instructions", "due_at", "max_score"):
        if field in data:
            setattr(assignment, field, data[field])
    db.session.commit()
    return {"id": assignment.id, "title": assignment.title}


@bp.delete("/assignments/<int:assignment_id>")
def delete_assignment(assignment_id: int):
    require_role("admin")
    assignment = db.session.get(Assignment, assignment_id)
    if not assignment:
        abort(404)
    db.session.delete(assignment)
    db.session.commit()
    return {"status": "deleted"}
