from flask import Flask, render_template, redirect, url_for, flash, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from config import Config
from models import db, User, LeaveRequest, AuditLog
from forms import LoginForm, LeaveApplicationForm, LeaveReviewForm



app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def create_tables():
    with app.app_context():
        db.create_all()
        # Check if admin user exists
        if not User.query.filter_by(username="admin").first():
            admin = User(
                username="admin",
                email="admin@example.com",   # ✅ added email
                first_name="System",
                last_name="Administrator",
                role="admin",
            )
            admin.set_password("admin123")  # ✅ set default password
            db.session.add(admin)
            db.session.commit()


def log_action(user_id, action):
    log = AuditLog(user_id=user_id, action=action)
    db.session.add(log)
    db.session.commit()

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            log_action(user.id, 'Logged in')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    log_action(current_user.id, 'Logged out')
    logout_user()
    return redirect(url_for('login'))

@app.route('/')
@login_required
def dashboard():
    if current_user.role == 'employee':
        leaves = LeaveRequest.query.filter_by(user_id=current_user.id).order_by(LeaveRequest.applied_on.desc()).all()
        return render_template('dashboard.html', leaves=leaves)
    elif current_user.role == 'manager':
        leaves = LeaveRequest.query.filter(LeaveRequest.status == 'Pending').order_by(LeaveRequest.applied_on.desc()).all()
        return render_template('manage_leaves.html', leaves=leaves)
    elif current_user.role == 'admin':
        users = User.query.all()
        leaves = LeaveRequest.query.all()
        return render_template('admin_dashboard.html', users=users, leaves=leaves)
    else:
        flash('Invalid role')
        return redirect(url_for('logout'))

@app.route('/apply_leave', methods=['GET', 'POST'])
@login_required
def apply_leave():
    if current_user.role != 'employee':
        flash('Access denied')
        return redirect(url_for('dashboard'))
    form = LeaveApplicationForm()
    if form.validate_on_submit():
        leave = LeaveRequest(
            user_id=current_user.id,
            start_date=form.start_date.data,
            end_date=form.end_date.data,
            reason=form.reason.data,
            status='Pending'
        )
        db.session.add(leave)
        db.session.commit()
        log_action(current_user.id, f'Applied for leave from {form.start_date.data} to {form.end_date.data}')
        flash('Leave application submitted')
        return redirect(url_for('dashboard'))
    return render_template('apply_leave.html', form=form)

@app.route('/review_leave/<int:leave_id>', methods=['GET', 'POST'])
@login_required
def review_leave(leave_id):
    if current_user.role != 'manager':
        flash('Access denied')
        return redirect(url_for('dashboard'))
    leave = LeaveRequest.query.get_or_404(leave_id)
    form = LeaveReviewForm()
    if form.validate_on_submit():
        leave.status = form.status.data
        leave.reviewed_by = current_user.id
        leave.reviewed_on = datetime.utcnow()
        db.session.commit()
        log_action(current_user.id, f'{form.status.data} leave request ID {leave_id}')
        flash(f'Leave request {form.status.data.lower()}')
        return redirect(url_for('dashboard'))
    return render_template('review_leave.html', leave=leave, form=form)

if __name__ == '__main__':
    with app.app_context():
        create_tables()
    app.run(debug=True)
   