from flask import Flask
import click
from flask.cli import with_appcontext
from .extensions import db, migrate, login_manager
from .config import Config


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    # Register blueprints
    from .auth.routes import auth_bp
    from .dashboard.routes import dashboard_bp
    from .courses.routes import courses_bp
    from .assignments.routes import assignments_bp
    from .lessons.routes import lessons_bp
    from .announcements.routes import announcements_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(courses_bp, url_prefix='/courses')
    app.register_blueprint(assignments_bp, url_prefix='/assignments')
    app.register_blueprint(lessons_bp, url_prefix='/lessons')
    app.register_blueprint(announcements_bp, url_prefix='/announcements')

    @app.route('/health')
    def health():
        return {'status': 'ok'}

    @app.cli.command('init-db')
    @with_appcontext
    def init_db():
        """Create all tables without Alembic migrations (dev quick start)."""
        from .extensions import db
        db.create_all()
        click.echo('Database initialized (create_all)')

    @app.cli.command('seed')
    @click.option('--with-demo', is_flag=True, help='Create demo users, courses, assignments')
    def seed(with_demo: bool):
        """Initialize database with base roles and optional demo data."""
        from .models import User, Role, Course, Assignment, Enrollment
        from .extensions import db

        # Idempotent seeding: create admin/teacher/student users if missing
        def get_or_create_user(email: str, name: str, role: str, password: str) -> User:
            user = User.query.filter_by(email=email).first()
            if user is None:
                user = User(name=name, email=email, role=role)
                user.set_password(password)
                db.session.add(user)
                db.session.commit()
            return user

        admin = get_or_create_user('admin@example.com', 'مدير النظام', Role.ADMIN, 'admin123')
        teacher = get_or_create_user('teacher@example.com', 'معلم', Role.TEACHER, 'teacher123')
        student = get_or_create_user('student@example.com', 'طالب', Role.STUDENT, 'student123')

        if with_demo:
            course = Course.query.filter_by(title='الرياضيات 101').first()
            if course is None:
                course = Course(title='الرياضيات 101', description='مقرر تمهيدي في الرياضيات', teacher_id=teacher.id)
                db.session.add(course)
                db.session.commit()

            if not Enrollment.query.filter_by(user_id=student.id, course_id=course.id).first():
                db.session.add(Enrollment(user_id=student.id, course_id=course.id))
                db.session.commit()

            if not Assignment.query.filter_by(course_id=course.id, title='واجب 1').first():
                db.session.add(Assignment(course_id=course.id, title='واجب 1', description='حل المسائل 1-5'))
                db.session.commit()

        click.echo('Seeding completed')

    return app
