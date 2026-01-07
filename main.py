import os
from datetime import datetime
import calendar
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-1234' # 보안 키
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///memory_storage.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- 데이터베이스 모델 ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.String(10), nullable=False) # '2025-01-01' 형식
    content = db.Column(db.Text, nullable=False)
    image_path = db.Column(db.String(200))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- 라우팅 설정 ---

# 메인 페이지: 2025년 월별 선택
@app.route('/')
def index():
    return render_template('index.html')

# 월별 캘린더 보기
@app.route('/calendar/<int:month>')
@login_required
def show_calendar(month):
    year = 2025
    cal = calendar.monthcalendar(year, month)
    return render_template('calendar.html', year=year, month=month, cal=cal)

# 특정 날짜의 피드 보기 및 업로드
@app.route('/day/<string:date>', methods=['GET', 'POST'])
@login_required
def day_detail(date):
    if request.method == 'POST':
        content = request.form.get('content')
        file = request.files.get('file')
        
        filename = None
        if file:
            filename = secure_filename(f"{date}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        
        new_post = Post(date=date, content=content, image_path=filename, user_id=current_user.id)
        db.session.add(new_post)
        db.session.commit()
        return redirect(url_for('day_detail', date=date))

    posts = Post.query.filter_by(date=date, user_id=current_user.id).all()
    return render_template('day_detail.html', date=date, posts=posts)

# 로그인/로그아웃 (데모용 간단 구현)
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        # 실제 서비스에서는 비밀번호 해싱 필수!
        user = User.query.filter_by(username=username).first()
        if user:
            login_user(user)
            return redirect(url_for('index'))
    return render_template('login.html')

if __name__ == '__main__':
    with app.app_context():
        db.create_all() # 데이터베이스 생성
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])
    app.run(debug=True)
