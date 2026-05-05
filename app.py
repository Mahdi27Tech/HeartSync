from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_socketio import SocketIO, emit, join_room, leave_room
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime, date
from PIL import Image
import os, uuid

app = Flask(__name__)
app.config['SECRET_KEY'] = 'change-this-in-production-xyz789'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///dating.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
socketio = SocketIO(app, cors_allowed_origins="*")

# ─── Models ───────────────────────────────────────────────────────────────────

from flask_login import UserMixin

class User(UserMixin, db.Model):
    id          = db.Column(db.Integer, primary_key=True)
    email       = db.Column(db.String(120), unique=True, nullable=False)
    password    = db.Column(db.String(200), nullable=False)
    name        = db.Column(db.String(80), nullable=False)
    birthday    = db.Column(db.Date, nullable=False)
    gender      = db.Column(db.String(20), nullable=False)
    gender_pref = db.Column(db.String(20), nullable=False)
    location    = db.Column(db.String(120))
    bio         = db.Column(db.Text)
    photo       = db.Column(db.String(200), default='default.jpg')
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def age(self):
        today = date.today()
        b = self.birthday
        return today.year - b.year - ((today.month, today.day) < (b.month, b.day))

class Swipe(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    swiper_id  = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    swiped_id  = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    liked      = db.Column(db.Boolean, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Match(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    user1_id   = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    user2_id   = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def other_user(self, user_id):
        if self.user1_id == user_id:
            return User.query.get(self.user2_id)
        return User.query.get(self.user1_id)

    def room_name(self):
        ids = sorted([self.user1_id, self.user2_id])
        return f"match_{ids[0]}_{ids[1]}"

class Message(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    match_id   = db.Column(db.Integer, db.ForeignKey('match.id'), nullable=False)
    sender_id  = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content    = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    sender     = db.relationship('User', foreign_keys=[sender_id])

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ─── Helpers ──────────────────────────────────────────────────────────────────

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_photo(file):
    ext = file.filename.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    img = Image.open(file)
    img.thumbnail((800, 800))
    img.save(path)
    return filename

def get_match(user1_id, user2_id):
    ids = sorted([user1_id, user2_id])
    return Match.query.filter_by(user1_id=ids[0], user2_id=ids[1]).first()

# ─── Auth Routes ──────────────────────────────────────────────────────────────

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('discover'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email       = request.form.get('email', '').strip().lower()
        password    = request.form.get('password', '')
        name        = request.form.get('name', '').strip()
        birthday    = request.form.get('birthday', '')
        gender      = request.form.get('gender', '')
        gender_pref = request.form.get('gender_pref', '')
        location    = request.form.get('location', '').strip()
        bio         = request.form.get('bio', '').strip()

        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'error')
            return redirect(url_for('register'))

        try:
            bday = datetime.strptime(birthday, '%Y-%m-%d').date()
        except ValueError:
            flash('Invalid birthday.', 'error')
            return redirect(url_for('register'))

        user = User(
            email=email,
            password=generate_password_hash(password),
            name=name,
            birthday=bday,
            gender=gender,
            gender_pref=gender_pref,
            location=location,
            bio=bio
        )

        if 'photo' in request.files and request.files['photo'].filename:
            f = request.files['photo']
            if allowed_file(f.filename):
                user.photo = save_photo(f)

        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash('Welcome to Bloom! 🌸', 'success')
        return redirect(url_for('discover'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user     = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('discover'))
        flash('Invalid email or password.', 'error')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

# ─── Profile ──────────────────────────────────────────────────────────────────

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        current_user.name        = request.form.get('name', current_user.name).strip()
        current_user.location    = request.form.get('location', '').strip()
        current_user.bio         = request.form.get('bio', '').strip()
        current_user.gender_pref = request.form.get('gender_pref', current_user.gender_pref)

        if 'photo' in request.files and request.files['photo'].filename:
            f = request.files['photo']
            if allowed_file(f.filename):
                current_user.photo = save_photo(f)

        db.session.commit()
        flash('Profile updated!', 'success')
        return redirect(url_for('profile'))

    return render_template('profile.html', user=current_user)

@app.route('/profile/<int:user_id>')
@login_required
def view_profile(user_id):
    user = User.query.get_or_404(user_id)
    match = get_match(current_user.id, user_id)
    return render_template('view_profile.html', user=user, match=match)

# ─── Discover / Swipe ─────────────────────────────────────────────────────────

@app.route('/discover')
@login_required
def discover():
    # already swiped
    swiped_ids = [s.swiped_id for s in Swipe.query.filter_by(swiper_id=current_user.id).all()]
    swiped_ids.append(current_user.id)

    query = User.query.filter(User.id.notin_(swiped_ids))
    if current_user.gender_pref != 'everyone':
        query = query.filter_by(gender=current_user.gender_pref)

    candidates = query.order_by(db.func.random()).limit(20).all()
    return render_template('discover.html', candidates=candidates)

@app.route('/swipe', methods=['POST'])
@login_required
def swipe():
    data      = request.get_json()
    swiped_id = int(data.get('user_id'))
    liked     = bool(data.get('liked'))

    if Swipe.query.filter_by(swiper_id=current_user.id, swiped_id=swiped_id).first():
        return jsonify({'match': False})

    s = Swipe(swiper_id=current_user.id, swiped_id=swiped_id, liked=liked)
    db.session.add(s)

    matched = False
    if liked:
        other = Swipe.query.filter_by(swiper_id=swiped_id, swiped_id=current_user.id, liked=True).first()
        if other:
            ids = sorted([current_user.id, swiped_id])
            if not Match.query.filter_by(user1_id=ids[0], user2_id=ids[1]).first():
                m = Match(user1_id=ids[0], user2_id=ids[1])
                db.session.add(m)
                matched = True

    db.session.commit()
    other_user = User.query.get(swiped_id)
    return jsonify({
        'match': matched,
        'other_name': other_user.name if matched else ''
    })

# ─── Matches ──────────────────────────────────────────────────────────────────

@app.route('/matches')
@login_required
def matches():
    my_matches = Match.query.filter(
        (Match.user1_id == current_user.id) | (Match.user2_id == current_user.id)
    ).order_by(Match.created_at.desc()).all()
    return render_template('matches.html', matches=my_matches)

# ─── Chat ─────────────────────────────────────────────────────────────────────

@app.route('/chat/<int:match_id>')
@login_required
def chat(match_id):
    match = Match.query.get_or_404(match_id)
    if current_user.id not in [match.user1_id, match.user2_id]:
        return redirect(url_for('matches'))
    other = match.other_user(current_user.id)
    messages = Message.query.filter_by(match_id=match_id).order_by(Message.created_at).all()
    return render_template('chat.html', match=match, other=other, messages=messages)

# ─── SocketIO Events ──────────────────────────────────────────────────────────

@socketio.on('join')
def on_join(data):
    room = data['room']
    join_room(room)

@socketio.on('send_message')
def handle_message(data):
    match_id  = data['match_id']
    content   = data['content'].strip()
    if not content:
        return

    match = Match.query.get(match_id)
    if not match or current_user.id not in [match.user1_id, match.user2_id]:
        return

    msg = Message(match_id=match_id, sender_id=current_user.id, content=content)
    db.session.add(msg)
    db.session.commit()

    emit('new_message', {
        'sender_id':   current_user.id,
        'sender_name': current_user.name,
        'content':     content,
        'time':        msg.created_at.strftime('%H:%M')
    }, room=match.room_name())

# ─── Upload serving ───────────────────────────────────────────────────────────

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    from flask import send_from_directory
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ─── Init ─────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    socketio.run(app, debug=True)
