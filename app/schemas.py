from marshmallow import Schema, fields, validate


class LessonCreateSchema(Schema):
    title = fields.Str(required=True, validate=validate.Length(min=1, max=255))
    description = fields.Str(allow_none=True)
    starts_at = fields.DateTime(allow_none=True)
    ends_at = fields.DateTime(allow_none=True)
    teacher_id = fields.Int(allow_none=True)


class LessonUpdateSchema(Schema):
    title = fields.Str(validate=validate.Length(min=1, max=255))
    description = fields.Str(allow_none=True)
    starts_at = fields.DateTime(allow_none=True)
    ends_at = fields.DateTime(allow_none=True)
    teacher_id = fields.Int(allow_none=True)


class LessonSchema(Schema):
    id = fields.Int()
    title = fields.Str()
    description = fields.Str(allow_none=True)
    starts_at = fields.DateTime(allow_none=True)
    ends_at = fields.DateTime(allow_none=True)
    teacher_id = fields.Int(allow_none=True)
    created_at = fields.DateTime()
    updated_at = fields.DateTime()


class AssignmentCreateSchema(Schema):
    lesson_id = fields.Int(required=True)
    title = fields.Str(required=True, validate=validate.Length(min=1, max=255))
    description = fields.Str(allow_none=True)
    due_at = fields.DateTime(allow_none=True)
    max_points = fields.Int(load_default=100, validate=validate.Range(min=1))


class AssignmentUpdateSchema(Schema):
    title = fields.Str(validate=validate.Length(min=1, max=255))
    description = fields.Str(allow_none=True)
    due_at = fields.DateTime(allow_none=True)
    max_points = fields.Int(validate=validate.Range(min=1))


class AssignmentSchema(Schema):
    id = fields.Int()
    lesson_id = fields.Int()
    title = fields.Str()
    description = fields.Str(allow_none=True)
    due_at = fields.DateTime(allow_none=True)
    max_points = fields.Int()
    created_by_id = fields.Int(allow_none=True)
    created_at = fields.DateTime()
    updated_at = fields.DateTime()


class SubmissionCreateSchema(Schema):
    content = fields.Str(allow_none=True)


class SubmissionSchema(Schema):
    id = fields.Int()
    assignment_id = fields.Int()
    student_id = fields.Int()
    content = fields.Str(allow_none=True)
    submitted_at = fields.DateTime()
    grade_points = fields.Int(allow_none=True)
    graded_at = fields.DateTime(allow_none=True)
    feedback = fields.Str(allow_none=True)


class GradeSchema(Schema):
    grade_points = fields.Int(required=True)
    feedback = fields.Str(allow_none=True)
