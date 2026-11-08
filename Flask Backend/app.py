# app.py - الملف الرئيسي لمنصة خالد سلمان
from flask import Flask, render_template, request, jsonify, redirect, url_for, send_from_directory, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import json
import uuid
from config import Config
from ai_generator import AIGenerator

# ===== تهيئة التطبيق =====
app = Flask(__name__)
app.config.from_object(Config)

# إنشاء المجلدات المطلوبة
for folder in [Config.UPLOAD_FOLDER, Config.GENERATED_FOLDER, Config.VIDEOS_FOLDER, Config.IMAGES_FOLDER]:
    os.makedirs(folder, exist_ok=True)

# ===== قاعدة البيانات =====
db = SQLAlchemy(app)

# ----- نماذج قاعدة البيانات -----
class Subscriber(db.Model):
    """جدول المشتركين"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    country = db.Column(db.String(50), default='غير محدد')
    plan = db.Column(db.String(20), default='free')
    courses_unlocked = db.Column(db.Text, default='{}')
    points = db.Column(db.Integer, default=0)
    referral_code = db.Column(db.String(20), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'name': self.name, 'email': self.email,
            'phone': self.phone, 'country': self.country, 'plan': self.plan,
            'points': self.points, 'created_at': self.created_at.strftime('%Y-%m-%d')
        }

class Course(db.Model):
    """جدول الكورسات"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    icon = db.Column(db.String(10), default='💻')
    episodes = db.Column(db.Integer, default=10)
    is_free = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'title': self.title, 'description': self.description,
            'icon': self.icon, 'episodes': self.episodes, 'is_free': self.is_free
        }

class Comment(db.Model):
    """جدول التعليقات"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120))
    message = db.Column(db.Text, nullable=False)
    replies = db.Column(db.Text, default='[]')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class UploadedFile(db.Model):
    """جدول الملفات المرفوعة"""
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(200), nullable=False)
    original_name = db.Column(db.String(200), nullable=False)
    file_type = db.Column(db.String(50))
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

# إنشاء الجداول
with app.app_context():
    db.create_all()

# ===== الكائنات المساعدة =====
ai_gen = AIGenerator()

#_allowed extensions
ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'webm'}
ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename, allowed_ext):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_ext

# ===== ROUTES - الصفحات =====

@app.route('/')
def index():
    """الصفحة الرئيسية"""
    courses = Course.query.all()
    return render_template('index.html', courses=courses)

@app.route('/admin')
def admin_page():
    """صفحة الإدارة"""
    if not session.get('admin_logged_in'):
        return redirect(url_for('index'))
    return render_template('admin.html')

@app.route('/courses')
def courses_page():
    """صفحة الكورسات"""
    courses = Course.query.all()
    return render_template('courses.html', courses=courses)

# ===== API ROUTES - للواجهة الأمامية =====

# --- اشتراك جديد ---
@app.route('/api/subscribe', methods=['POST'])
def api_subscribe():
    data = request.get_json()
    if not data or not data.get('name') or not data.get('email') or not data.get('phone'):
        return jsonify({'success': False, 'message': 'بيانات ناقصة'}), 400

    # التحقق من عدم التكرار
    existing = Subscriber.query.filter_by(email=data['email']).first()
    if existing:
        return jsonify({'success': False, 'message': 'هذا البريد مسجل مسبقاً'}), 409

    import random, string
    referral_code = 'USER' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

    subscriber = Subscriber(
        name=data['name'],
        email=data['email'],
        phone=data['phone'],
        country=data.get('country', 'غير محدد'),
        plan=data.get('plan', 'free'),
        referral_code=referral_code,
        points=10
    )

    # فتح الكورسات تلقائياً للمشتركين
    if data.get('plan') != 'free':
        subscriber.courses_unlocked = json.dumps({str(c.id): True for c in Course.query.all()})

    db.session.add(subscriber)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': f'مرحباً {data["name"]}! تم التسجيل بنجاح',
        'subscriber': subscriber.to_dict()
    })

# --- جلب الكورسات ---
@app.route('/api/courses', methods=['GET'])
def api_get_courses():
    courses = Course.query.all()
    return jsonify([c.to_dict() for c in courses])

# --- إضافة كورس (من الإدارة) ---
@app.route('/api/courses', methods=['POST'])
def api_add_course():
    if not session.get('admin_logged_in'):
        return jsonify({'success': False, 'message': 'غير مصرح'}), 403

    data = request.get_json()
    course = Course(
        title=data['title'],
        description=data.get('description', ''),
        icon=data.get('icon', '💻'),
        episodes=data.get('episodes', 10),
        is_free=data.get('is_free', False)
    )
    db.session.add(course)
    db.session.commit()
    return jsonify({'success': True, 'course': course.to_dict()})

# --- حذف كورس ---
@app.route('/api/courses/', methods=['DELETE'])
def api_delete_course(course_id):
    if not session.get('admin_logged_in'):
        return jsonify({'success': False, 'message': 'غير مصرح'}), 403
    course = Course.query.get_or_404(course_id)
    db.session.delete(course)
    db.session.commit()
    return jsonify({'success': True})

# --- التعليقات ---
@app.route('/api/comments', methods=['GET'])
def api_get_comments():
    comments = Comment.query.order_by(Comment.created_at.desc()).all()
    result = []
    for c in comments:
        result.append({
            'id': c.id, 'name': c.name, 'email': c.email,
            'message': c.message, 'replies': json.loads(c.replies),
            'created_at': c.created_at.strftime('%Y-%m-%d %H:%M')
        })
    return jsonify(result)

@app.route('/api/comments', methods=['POST'])
def api_add_comment():
    data = request.get_json()
    comment = Comment(
        name=data['name'],
        email=data.get('email', ''),
        message=data['message']
    )
    db.session.add(comment)
    db.session.commit()
    return jsonify({'success': True, 'comment': comment.id})

@app.route('/api/comments//reply', methods=['POST'])
def api_reply_comment(comment_id):
    data = request.get_json()
    comment = Comment.query.get_or_404(comment_id)
    replies = json.loads(comment.replies)
    replies.append({
        'name': data.get('name', 'خالد سلمان'),
        'message': data['message'],
        'is_admin': data.get('is_admin', False),
        'time': datetime.now().strftime('%Y-%m-%d %H:%M')
    })
    comment.replies = json.dumps(replies)
    db.session.commit()
    return jsonify({'success': True})

# --- تسجيل دخول الإدارة ---
@app.route('/api/admin/login', methods=['POST'])
def api_admin_login():
    data = request.get_json()
    if data.get('code') == Config.ADMIN_CODE:
        session['admin_logged_in'] = True
        return jsonify({'success': True, 'message': 'مرحباً بك في لوحة الإدارة'})
    return jsonify({'success': False, 'message': 'الرمز السري غير صحيح'}), 401

@app.route('/api/admin/logout', methods=['POST'])
def api_admin_logout():
    session.pop('admin_logged_in', None)
    return jsonify({'success': True})

# --- فتح/إغلاق الكورسات لمشترك ---
@app.route('/api/admin/toggle-course-access', methods=['POST'])
def api_toggle_course_access():
    if not session.get('admin_logged_in'):
        return jsonify({'success': False}), 403
    data = request.get_json()
    subscriber = Subscriber.query.get_or_404(data['subscriber_id'])
    unlocked = json.loads(subscriber.courses_unlocked) if subscriber.courses_unlocked != '{}' else {}
    course_id = str(data['course_id'])
    if course_id in unlocked:
        del unlocked[course_id]
    else:
        unlocked[course_id] = True
    subscriber.courses_unlocked = json.dumps(unlocked)
    db.session.commit()
    return jsonify({'success': True})

# --- رفع فيديو لكورس ---
@app.route('/api/upload/video', methods=['POST'])
def api_upload_video():
    if not session.get('admin_logged_in'):
        return jsonify({'success': False}), 403

    if 'video' not in request.files:
        return jsonify({'success': False, 'message': 'لا يوجد ملف'}), 400

    video = request.files['video']
    course_id = request.form.get('course_id')
    episode_num = request.form.get('episode_num', 1)

    if video.filename == '':
        return jsonify({'success': False, 'message': 'لا يوجد ملف'}), 400

    if not allowed_file(video.filename, ALLOWED_VIDEO_EXTENSIONS):
        return jsonify({'success': False, 'message': 'صيغة غير مدعومة'}), 400

    # حفظ الفيديو باسم منظم
    ext = video.filename.rsplit('.', 1)[1].lower()
    filename = f'course{course_id}-ep{episode_num}.{ext}'
    filepath = os.path.join(Config.VIDEOS_FOLDER, filename)
    video.save(filepath)

    # تسجيل في قاعدة البيانات
    uploaded = UploadedFile(
        filename=filename,
        original_name=video.filename,
        file_type='video',
        course_id=course_id
    )
    db.session.add(uploaded)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'تم رفع الفيديو بنجاح',
        'filename': filename,
        'path': f'/static/videos/{filename}'
    })

# --- رفع صورة ---
@app.route('/api/upload/image', methods=['POST'])
def api_upload_image():
    if not session.get('admin_logged_in'):
        return jsonify({'success': False}), 403

    if 'image' not in request.files:
        return jsonify({'success': False}), 400

    image = request.files['image']
    if image.filename == '' or not allowed_file(image.filename, ALLOWED_IMAGE_EXTENSIONS):
        return jsonify({'success': False, 'message': 'صيغة غير مدعومة'}), 400

    ext = image.filename.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(Config.IMAGES_FOLDER, filename)
    image.save(filepath)

    return jsonify({
        'success': True,
        'message': 'تم رفع الصورة بنجاح',
        'filename': filename,
        'path': f'/static/images/{filename}'
    })

# --- توليد محتوى بالذكاء الاصطناعي ---
@app.route('/api/ai/generate-image', methods=['POST'])
def api_ai_generate_image():
    if not session.get('admin_logged_in'):
        return jsonify({'success': False}), 403

    data = request.get_json()
    prompt = data.get('prompt', '')
    if not prompt:
        return jsonify({'success': False, 'message': 'أدخل وصف الصورة'}), 400

    result = ai_gen.generate_image(prompt)
    return jsonify(result)

@app.route('/api/ai/generate-video', methods=['POST'])
def api_ai_generate_video():
    if not session.get('admin_logged_in'):
        return jsonify({'success': False}), 403

    data = request.get_json()
    prompt = data.get('prompt', '')
    if not prompt:
        return jsonify({'success': False, 'message': 'أدخل وصف الفيديو'}), 400

    result = ai_gen.generate_video(prompt)
    return jsonify(result)

# --- إحصائيات الإدارة ---
@app.route('/api/admin/stats', methods=['GET'])
def api_admin_stats():
    if not session.get('admin_logged_in'):
        return jsonify({'success': False}), 403
    return jsonify({
        'subscribers': Subscriber.query.count(),
        'courses': Course.query.count(),
        'comments': Comment.query.count(),
        'uploads': UploadedFile.query.count()
    })

# --- جلب المشتركين ---
@app.route('/api/admin/subscribers', methods=['GET'])
def api_admin_subscribers():
    if not session.get('admin_logged_in'):
        return jsonify({'success': False}), 403
    subscribers = Subscriber.query.order_by(Subscriber.created_at.desc()).all()
    return jsonify([s.to_dict() for s in subscribers])

# --- جلب الفيديوهات لكورس ---
@app.route('/api/courses//videos', methods=['GET'])
def api_course_videos(course_id):
    videos = UploadedFile.query.filter_by(course_id=course_id, file_type='video').all()
    return jsonify([{
        'id': v.id,
        'filename': v.filename,
        'original_name': v.original_name,
        'path': f'/static/videos/{v.filename}',
        'uploaded_at': v.uploaded_at.strftime('%Y-%m-%d')
    } for v in videos])

# ===== تشغيل التطبيق =====
if __name__ == '__main__':
    print("\n" + "="*50)
    print("🌐 منصة خالد سلمان الرقمية")
    print("🚀 الخادم يعمل على: http://localhost:5000")
    print("🔐 لوحة الإدارة: http://localhost:5000/admin")
    print("="*50 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)