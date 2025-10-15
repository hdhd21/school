# Edu Platform (Flask)

واجهات لإدارة الدروس والواجبات والتسليمات.

## التشغيل محلياً

- أنشئ بيئة افتراضية أو استخدم النظام مباشرة:

```bash
pip install -r requirements.txt
export FLASK_APP=wsgi.py
flask --app wsgi run --port 8000 --reload
```

أو باستخدام SQLite بدون ترحيلات أثناء التجربة الأولى:

```bash
flask --app wsgi create-db
```

## نقاط النهاية الأساسية

- الدروس
  - POST `/api/v1/lessons` (X-Role: teacher/admin)
  - GET  `/api/v1/lessons`
  - GET  `/api/v1/lessons/{id}`
  - PATCH `/api/v1/lessons/{id}` (X-Role: teacher/admin)
  - DELETE `/api/v1/lessons/{id}` (X-Role: admin)

- الواجبات (مرتبطة بالدرس)
  - POST `/api/v1/lessons/{lesson_id}/assignments` (X-Role: teacher/admin)
  - GET  `/api/v1/lessons/{lesson_id}/assignments`
  - GET  `/api/v1/assignments/{assignment_id}`
  - PATCH `/api/v1/assignments/{assignment_id}` (X-Role: teacher/admin)
  - DELETE `/api/v1/assignments/{assignment_id}` (X-Role: admin)

- التسليمات
  - POST `/api/v1/assignments/{assignment_id}/submissions` (X-Role: student/admin)
  - GET  `/api/v1/assignments/{assignment_id}/submissions` (X-Role: teacher/admin)
  - POST `/api/v1/submissions/{submission_id}/grade` (X-Role: teacher/admin)

## ملاحظات
- طبقة صلاحيات مبدئية عبر ترويسة `X-Role`.
- نموذج بيانات أساسي في `app/models.py`.
- يمكن توصيل PostgreSQL عبر متغير البيئة `DATABASE_URL`.
