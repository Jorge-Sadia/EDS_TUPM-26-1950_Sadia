import json, os
import pandas as pd
from flask import Flask, render_template, redirect, url_for, flash, send_from_directory, abort
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User
from forms import RegisterForm, LoginForm, LogoutForm
from analysis.pipeline import run_full_pipeline

app = Flask(__name__, instance_relative_config=True)
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'dev-placeholder-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'users.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

@app.context_processor
def inject_logout_form():
    return dict(logout_form=LogoutForm())

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash("An account with that email already exists.")
            return redirect(url_for('register'))
        user = User(email=form.email.data, password=generate_password_hash(form.password.data))
        db.session.add(user)
        db.session.commit()
        flash("Registration successful! Please sign in.")
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash("Invalid email or password.")
    return render_template('login.html', form=form)

@app.route('/logout', methods=['POST'])
@login_required
def logout():
    form = LogoutForm()
    if form.validate_on_submit():
        logout_user()
        return render_template('signout.html')
    return redirect(url_for('home'))

@app.route('/dashboard')
@login_required
def dashboard():
    if not os.path.exists("outputs/tables/summary.json"):
        run_full_pipeline()
    with open("outputs/tables/summary.json", "r", encoding="utf-8") as f:
        summary = json.load(f)
    stats_rows = pd.read_csv("outputs/tables/descriptive_stats.csv").to_dict(orient="records")
    return render_template('dashboard.html', summary=summary, stats_rows=stats_rows)

@app.route('/dataset')
@login_required
def dataset_view():
    if not os.path.exists("outputs/tables/summary.json"):
        run_full_pipeline()
    with open("outputs/tables/summary.json", "r", encoding="utf-8") as f:
        summary = json.load(f)
    stats_html = pd.read_csv("outputs/tables/descriptive_stats.csv").to_html(index=False)
    group_html = pd.read_csv("outputs/tables/group_comparison.csv").to_html(index=False)
    preview_html = pd.read_csv("data/cleaned_grd04_subset.csv").head(15).to_html(index=False)
    return render_template('dataset.html', summary=summary, stats_table=stats_html, group_table=group_html, preview_table=preview_html)

@app.route('/run-pipeline', methods=['POST'])
@login_required
def run_pipeline_route():
    try:
        run_full_pipeline()
        flash("Research data pipeline executed and outputs updated!")
    except Exception as e:
        flash(f"Pipeline Error: {e}")
    return redirect(url_for('dashboard'))

@app.route('/outputs/<folder>/<filename>')
@login_required
def protected_output(folder, filename):
    if folder not in ('static', 'animations', 'tables'):
        abort(404)
    return send_from_directory(os.path.join('outputs', folder), filename)

if __name__ == '__main__':
    os.makedirs(app.instance_path, exist_ok=True)
    with app.app_context():
        db.create_all()
    app.run(debug=True)
