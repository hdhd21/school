from flask import Blueprint, request, abort
from sqlalchemy.exc import IntegrityError
from ..extensions import db
from ..models import Lesson, User

bp = Blueprint("lessons", __name__)


def require_role(*allowed_roles: str):
    role = request.headers.get("X-Role", "student").lower()
    if role not in allowed_roles:
        abort(403, description="Forbidden: insufficient role")


@bp.post("/lessons")
def create_lesson():
    require_role("teacher", "admin")
    data = request.get_json(force=True) or {}
    title = data.get("title")
    teacher_id = data.get("teacher_id")

    if not title or not teacher_id:
        abort(400, description="title and teacher_id are required")

    teacher = db.session.get(User, teacher_id)
    if not teacher or teacher.role not in ("teacher", "admin"):
        abort(400, description="invalid teacher_id")

    lesson = Lesson(
        title=title,
        description=data.get("description"),
        start_at=data.get("start_at"),
        duration_minutes=data.get("duration_minutes"),
        teacher_id=teacher_id,
    )
    db.session.add(lesson)
    db.session.commit()
    return {"id": lesson.id, "title": lesson.title}, 201


@bp.get("/lessons")
def list_lessons():
    query = Lesson.query.order_by(Lesson.created_at.desc())
    items = [
        {
            "id": l.id,
            "title": l.title,
            "teacher_id": l.teacher_id,
            "start_at": l.start_at.isoformat() if l.start_at else None,
        }
        for l in query.all()
    ]
    return {"items": items}


@bp.get("/lessons/<int:lesson_id>")
def get_lesson(lesson_id: int):
    lesson = db.session.get(Lesson, lesson_id)
    if not lesson:
        abort(404)
    return {
        "id": lesson.id,
        "title": lesson.title,
        "description": lesson.description,
        "teacher_id": lesson.teacher_id,
    }


@bp.patch("/lessons/<int:lesson_id>")
def update_lesson(lesson_id: int):
    require_role("teacher", "admin")
    lesson = db.session.get(Lesson, lesson_id)
    if not lesson:
        abort(404)
    data = request.get_json(force=True) or {}
    for field in ("title", "description", "start_at", "duration_minutes"):
        if field in data:
            setattr(lesson, field, data[field])
    db.session.commit()
    return {"id": lesson.id, "title": lesson.title}


@bp.delete("/lessons/<int:lesson_id>")
def delete_lesson(lesson_id: int):
    require_role("admin")
    lesson = db.session.get(Lesson, lesson_id)
    if not lesson:
        abort(404)
    db.session.delete(lesson)
    db.session.commit()
    return {"status": "deleted"}
