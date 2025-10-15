from __future__ import annotations
from datetime import datetime
from typing import Optional
from .extensions import db


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class User(db.Model, TimestampMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    full_name = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, default="student")  # student | teacher | admin

    lessons = db.relationship("Lesson", back_populates="teacher", lazy=True)
    submissions = db.relationship("Submission", back_populates="student", lazy=True)


class Lesson(db.Model, TimestampMixin):
    __tablename__ = "lessons"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    start_at = db.Column(db.DateTime, nullable=True)
    duration_minutes = db.Column(db.Integer, nullable=True)

    teacher_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    teacher = db.relationship("User", back_populates="lessons")

    assignments = db.relationship("Assignment", back_populates="lesson", cascade="all, delete-orphan", lazy=True)


class Assignment(db.Model, TimestampMixin):
    __tablename__ = "assignments"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    instructions = db.Column(db.Text, nullable=True)
    due_at = db.Column(db.DateTime, nullable=True)
    max_score = db.Column(db.Float, nullable=False, default=100.0)

    lesson_id = db.Column(db.Integer, db.ForeignKey("lessons.id"), nullable=False)
    lesson = db.relationship("Lesson", back_populates="assignments")

    submissions = db.relationship("Submission", back_populates="assignment", cascade="all, delete-orphan", lazy=True)


class Submission(db.Model, TimestampMixin):
    __tablename__ = "submissions"

    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=True)  # URL or text answer
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    score = db.Column(db.Float, nullable=True)
    feedback = db.Column(db.Text, nullable=True)

    assignment_id = db.Column(db.Integer, db.ForeignKey("assignments.id"), nullable=False)
    assignment = db.relationship("Assignment", back_populates="submissions")

    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    student = db.relationship("User", back_populates="submissions")
