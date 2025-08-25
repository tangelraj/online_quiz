from flask import Flask, render_template, redirect, url_for, flash, request, abort
from config import Config
from models import db, User, Question, Choice, Attempt, AttemptAnswer
from forms import RegistrationForm, LoginForm
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import RadioField, SubmitField
from wtforms.validators import DataRequired
from datetime import datetime

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = 'login'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        form = RegistrationForm()
        if form.validate_on_submit():
            # check uniqueness
            if User.query.filter_by(username=form.username.data).first() or User.query.filter_by(email=form.email.data).first():
                flash('Username or email already exists', 'warning')
                return redirect(url_for('register'))

            user = User(username=form.username.data, email=form.email.data)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            flash('Registration successful. Please login.', 'success')
            return redirect(url_for('login'))
        return render_template('register.html', form=form)

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data).first()
            if user and user.check_password(form.password.data):
                login_user(user)
                flash('Logged in successfully.', 'success')
                return redirect(url_for('dashboard'))
            flash('Invalid email or password', 'danger')
        return render_template('login.html', form=form)

    @app.route('/logout')
    @login_required
    def logout():
        logout_user()
        flash('Logged out.', 'info')
        return redirect(url_for('login'))

    @app.route('/dashboard')
    @login_required
    def dashboard():
        attempts = Attempt.query.filter_by(user_id=current_user.id).order_by(Attempt.timestamp.desc()).all()
        return render_template('dashboard.html', attempts=attempts)

    @app.route('/quiz', methods=['GET', 'POST'])
    @login_required
    def quiz():
        questions = Question.query.all()
        if not questions:
            flash('No quiz available. Please ask admin to add questions.', 'warning')
            return redirect(url_for('dashboard'))

        # Build dynamic form class with one RadioField per question
        class DynamicQuizForm(FlaskForm):
            pass

        for q in questions:
            choices = [(str(c.id), c.text) for c in q.choices]
            setattr(DynamicQuizForm, f'q_{q.id}', RadioField(q.text, choices=choices, validators=[DataRequired()]))

        setattr(DynamicQuizForm, 'submit', SubmitField('Submit Quiz'))

        form = DynamicQuizForm()
        if form.validate_on_submit():
            # create Attempt, compute score, store answers
            attempt = Attempt(user_id=current_user.id, score=0, timestamp=datetime.utcnow())
            db.session.add(attempt)
            db.session.flush()  # get attempt.id

            score = 0
            for q in questions:
                field_name = f'q_{q.id}'
                selected_value = getattr(form, field_name).data
                selected_id = int(selected_value)
                choice = Choice.query.get(selected_id)
                if choice and choice.is_correct:
                    score += 1
                answer = AttemptAnswer(attempt_id=attempt.id, question_id=q.id, choice_id=selected_id)
                db.session.add(answer)

            attempt.score = score
            db.session.commit()
            flash(f'Quiz submitted — score {score}/{len(questions)}', 'success')
            return redirect(url_for('results', attempt_id=attempt.id))

        return render_template('quiz.html', form=form)

    @app.route('/results/<int:attempt_id>')
    @login_required
    def results(attempt_id):
        attempt = Attempt.query.get_or_404(attempt_id)
        if attempt.user_id != current_user.id:
            abort(403)
        details = []
        for ans in attempt.answers:
            q = Question.query.get(ans.question_id)
            selected = Choice.query.get(ans.choice_id)
            correct = Choice.query.filter_by(question_id=q.id, is_correct=True).first()
            details.append((q, selected, correct))
        return render_template('results.html', attempt=attempt, details=details)

    return app

if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        db.create_all()
    app.run(debug=True)
