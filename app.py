import os
import io
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, send_file
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

app = Flask(__name__)
app.config['SECRET_KEY'] = 'digital-diary-secret-key-2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///diary.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

UPLOAD_FOLDER = os.path.join('static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)

# ----------------- Database Models -----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    entries = db.relationship('Entry', backref='author', lazy=True)

class Entry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    date = db.Column(db.String(50), nullable=False)
    mood = db.Column(db.String(50), default='Calm')
    category = db.Column(db.String(50), default='Personal')
    image = db.Column(db.String(120), nullable=True)
    favorite = db.Column(db.Boolean, default=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

with app.app_context():
    db.create_all()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ----------------- Sentiment Analysis Engine -----------------
POSITIVE_WORDS = {
    'happy', 'great', 'good', 'excellent', 'completed', 'success', 'achieved',
    'excited', 'wonderful', 'love', 'best', 'productive', 'learned', 'proud',
    'peaceful', 'calm', 'joy', 'awesome', 'win', 'solved', 'passed', 'enjoyed'
}
NEGATIVE_WORDS = {
    'sad', 'bad', 'tired', 'exhausted', 'angry', 'stressed', 'failed', 'hard',
    'difficult', 'worried', 'anxious', 'upset', 'hate', 'pain', 'late', 'lost',
    'frustrated', 'confused', 'sick', 'boring', 'depressed', 'annoyed'
}

def analyze_entry_sentiment(text):
    words = [w.strip(".,!?;:()[]\"'").lower() for w in text.split()]
    if not words:
        return {"label": "Neutral", "score": 50}
    pos = sum(1 for w in words if w in POSITIVE_WORDS)
    neg = sum(1 for w in words if w in NEGATIVE_WORDS)
    total_matched = pos + neg
    if total_matched == 0:
        return {"label": "Neutral", "score": 50}
    ratio = int((pos / total_matched) * 100)
    if ratio >= 60:
        return {"label": "Positive", "score": ratio}
    elif ratio <= 40:
        return {"label": "Challenging", "score": ratio}
    return {"label": "Balanced", "score": ratio}

# ----------------- Application Routes -----------------
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
        
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        if User.query.filter_by(username=username).first():
            error = "Username already exists. Please pick another."
        elif User.query.filter_by(email=email).first():
            error = "Email address already registered."
        elif not username or not password or not email:
            error = "All fields are required."
        else:
            new_user = User(username=username, email=email, password=password)
            db.session.add(new_user)
            db.session.commit()
            session['user_id'] = new_user.id
            session['username'] = new_user.username
            return redirect(url_for('dashboard'))

    return render_template('register.html', error=error)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        user = User.query.filter_by(username=username).first()
        if user and user.password == password:
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('dashboard'))
        else:
            error = "Invalid username or password."

    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    entries = Entry.query.filter_by(user_id=user_id).order_by(Entry.id.desc()).all()

    total_words = 0
    mood_distribution = {'Calm': 0, 'Happy': 0, 'Excited': 0, 'Tired': 0, 'Sad': 0, 'Angry': 0}
    cat_distribution = {'Personal': 0, 'Study': 0, 'Work': 0, 'Health': 0, 'Ideas': 0, 'Travel': 0}

    for e in entries:
        e.sentiment = analyze_entry_sentiment(e.content)
        total_words += len(e.content.split())
        if e.mood in mood_distribution:
            mood_distribution[e.mood] += 1
        if e.category in cat_distribution:
            cat_distribution[e.category] += 1

    dominant_mood = max(mood_distribution, key=mood_distribution.get) if entries else "Calm"

    stats = {
        'total': len(entries),
        'favorites': sum(1 for e in entries if e.favorite),
        'personal': cat_distribution['Personal'],
        'study': cat_distribution['Study'],
        'work': cat_distribution['Work'],
        'health': cat_distribution['Health'],
        'total_words': total_words,
        'dominant_mood': dominant_mood,
        'mood_counts': list(mood_distribution.values()),
        'cat_counts': list(cat_distribution.values())
    }

    return render_template('dashboard.html', entries=entries, stats=stats)

# --- DEDICATED SAVE ENTRY FUNCTION ROUTE ---
@app.route('/save_entry', methods=['POST'])
def save_entry():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    content = request.form.get('content', '').strip()
    mood = request.form.get('mood', 'Calm')
    category = request.form.get('category', 'Personal')
    image_file = request.files.get('image')

    image_filename = None
    if image_file and image_file.filename != '' and allowed_file(image_file.filename):
        base_name = secure_filename(image_file.filename)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_")
        image_filename = timestamp + base_name
        image_file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))

    if content:
        new_entry = Entry(
            content=content,
            date=datetime.now().strftime("%d %b %Y, %I:%M %p"),
            mood=mood,
            category=category,
            image=image_filename,
            user_id=user_id
        )
        db.session.add(new_entry)
        db.session.commit()

    return redirect(url_for('dashboard'))

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    entry = Entry.query.filter_by(id=id, user_id=session['user_id']).first_or_404()

    if request.method == 'POST':
        entry.content = request.form.get('content', '').strip()
        entry.mood = request.form.get('mood', 'Calm')
        entry.category = request.form.get('category', 'Personal')

        image_file = request.files.get('image')
        if image_file and image_file.filename != '' and allowed_file(image_file.filename):
            base_name = secure_filename(image_file.filename)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_")
            image_filename = timestamp + base_name
            image_file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))
            entry.image = image_filename

        db.session.commit()
        return redirect(url_for('dashboard'))

    return render_template('edit.html', entry=entry)

@app.route('/delete/<int:id>')
def delete(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    entry = Entry.query.filter_by(id=id, user_id=session['user_id']).first_or_404()
    if entry.image:
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], entry.image)
        if os.path.exists(image_path):
            try:
                os.remove(image_path)
            except OSError:
                pass

    db.session.delete(entry)
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/favorite/<int:id>')
def favorite(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    entry = Entry.query.filter_by(id=id, user_id=session['user_id']).first_or_404()
    entry.favorite = not entry.favorite
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user = User.query.get_or_404(session['user_id'])
    total_entries = Entry.query.filter_by(user_id=user.id).count()
    return render_template('profile.html', user=user, total_entries=total_entries)

@app.route('/download_pdf/<int:id>')
def download_pdf(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    entry = Entry.query.filter_by(id=id, user_id=session['user_id']).first_or_404()
    user = User.query.get(session['user_id'])
    sentiment = analyze_entry_sentiment(entry.content)

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    p.setTitle(f"Digital_Diary_Entry_{entry.id}")

    p.setFont("Helvetica-Bold", 18)
    p.drawString(50, 750, f"Digital Diary Entry - {entry.date}")

    p.setFont("Helvetica-Oblique", 10.5)
    p.drawString(50, 730, f"Mood: {entry.mood}  |  Category: {entry.category}  |  Sentiment: {sentiment['label']} ({sentiment['score']}%)  |  Author: {user.username}")

    p.setLineWidth(1)
    p.line(50, 715, 560, 715)

    p.setFont("Helvetica", 11)
    text_object = p.beginText(50, 685)
    text_object.setLeading(18)

    max_chars_per_line = 78
    for raw_line in entry.content.split('\n'):
        words = raw_line.split(' ')
        current_line = ""
        for word in words:
            if len(current_line) + len(word) + 1 <= max_chars_per_line:
                current_line = f"{current_line} {word}".strip()
            else:
                text_object.textLine(current_line)
                current_line = word
        if current_line:
            text_object.textLine(current_line)

    p.drawText(text_object)

    p.setFont("Helvetica", 9)
    p.setStrokeColorRGB(0.5, 0.5, 0.5)
    p.setLineWidth(0.5)
    p.line(50, 60, 560, 60)
    p.drawString(50, 45, "Generated securely by Digital Diary Web Application")
    p.drawRightString(560, 45, "Page 1 of 1")

    p.showPage()
    p.save()

    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"Digital_Diary_{entry.id}.pdf",
        mimetype='application/pdf'
    )

@app.route('/export_all_pdf')
def export_all_pdf():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user = User.query.get_or_404(session['user_id'])
    entries = Entry.query.filter_by(user_id=user.id).order_by(Entry.id.desc()).all()

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    p.setTitle(f"Complete_Journal_{user.username}")

    y = 750
    p.setFont("Helvetica-Bold", 20)
    p.drawString(50, y, f"Complete Digital Diary Archive - {user.username}")
    y -= 20
    p.setFont("Helvetica-Oblique", 11)
    p.drawString(50, y, f"Total Reflections: {len(entries)}   |   Exported on: {datetime.now().strftime('%d %b %Y')}")
    y -= 15
    p.line(50, y, 560, y)
    y -= 30

    for idx, entry in enumerate(entries, start=1):
        if y < 140:
            p.showPage()
            y = 750

        p.setFont("Helvetica-Bold", 12)
        p.drawString(50, y, f"{idx}. [{entry.category}] - {entry.date} (Mood: {entry.mood})")
        y -= 18

        p.setFont("Helvetica", 10.5)
        words = entry.content.replace('\n', ' ').split(' ')
        line = ""
        for w in words:
            if len(line) + len(w) + 1 <= 82:
                line = f"{line} {w}".strip()
            else:
                p.drawString(60, y, line)
                y -= 15
                line = w
                if y < 80:
                    p.showPage()
                    y = 750
        if line:
            p.drawString(60, y, line)
            y -= 25

    p.save()
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"Complete_Diary_{user.username}.pdf",
        mimetype='application/pdf'
    )

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)