from app import create_app
from models import db, Question, Choice

app = create_app()

with app.app_context():
    db.create_all()
    if Question.query.first():
        print('Database already has questions; skipping seed.')
    else:
        q1 = Question(text='What is the capital of France?')
        q1.choices = [
            Choice(text='Paris', is_correct=True),
            Choice(text='London', is_correct=False),
            Choice(text='Berlin', is_correct=False),
            Choice(text='Rome', is_correct=False),
        ]

        q2 = Question(text='What is 2 + 2?')
        q2.choices = [
            Choice(text='3', is_correct=False),
            Choice(text='4', is_correct=True),
            Choice(text='5', is_correct=False),
            Choice(text='22', is_correct=False),
        ]

        db.session.add_all([q1, q2])
        db.session.commit()
        print('Seeded sample questions.')
