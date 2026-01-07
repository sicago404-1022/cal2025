import os
import calendar
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash # 보안 추가

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-1234'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///memory_storage.db'
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads') # 경로 설정 최적화

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- 데이터베이스 모델 ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False) # 해시 저장을 위해 길이 늘림

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.String(10), nullable=False) 
    content = db.Column(db.Text, nullable=False)
    image_path = db.Column(db.String(200))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- 라우팅 설정 ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/calendar/<int:month>')
@login_required
def show_calendar(month):
    if not (1 <= month <= 12):
        return redirect(url_for('index'))
    year = 2025
    cal = calendar.monthcalendar(year, month)
    return render_template('calendar.html', year=year, month=month, cal=cal)

@app.route('/day/<string:date>', methods=['GET', 'POST'])
@login_required
def day_detail(date):
    if request.method == 'POST':
        content = request.form.get('content')
        file = request.files.get('file')
        
        filename = None
        if file and file.filename != '': # 파일 선택 여부 확인
            filename = secure_filename(f"{date}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        
        new_post = Post(date=date, content=content, image_path=filename, user_id=current_user.id)
        db.session.add(new_post)
        db.session.commit()
        return redirect(url_for('day_detail', date=date))

    posts = Post.query.filter_by(date=date, user_id=current_user.id).all()
    return render_template('day_detail.html', date=date, posts=posts)

# 회원가입 (테스트를 위해 추가)
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('이미 존재하는 아이디입니다.')
            return redirect(url_for('register'))
            
        hashed_pw = generate_password_hash(password)
        new_user = User(username=username, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('아이디 또는 비밀번호가 틀렸습니다.')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])
    app.run(debug=True)
