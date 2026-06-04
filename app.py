import os
import sqlite3
import hashlib
import secrets
import uuid
from datetime import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, jsonify, send_from_directory
)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', secrets.token_hex(32))

# ─────────────────────────────────────────────
# Upload configuration
# ─────────────────────────────────────────────
BASE_DIR        = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER   = os.path.join(BASE_DIR, 'static', 'uploads')
ALLOWED_IMAGES  = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'svg'}
ALLOWED_VIDEOS  = {'mp4', 'webm', 'ogg', 'mov', 'avi', 'mkv'}
ALLOWED_ALL     = ALLOWED_IMAGES | ALLOWED_VIDEOS
MAX_IMAGE_SIZE  = 10 * 1024 * 1024   # 10 MB
MAX_VIDEO_SIZE  = 200 * 1024 * 1024  # 200 MB

app.config['UPLOAD_FOLDER']   = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_VIDEO_SIZE

# Create upload sub-folders
for sub in ('images', 'videos', 'thumbnails', 'avatars'):
    os.makedirs(os.path.join(UPLOAD_FOLDER, sub), exist_ok=True)

# ─────────────────────────────────────────────
# Database
# ─────────────────────────────────────────────
DATABASE = os.path.join(BASE_DIR, 'database.db')


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur  = conn.cursor()

    cur.execute('''
        CREATE TABLE IF NOT EXISTS contacts (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    NOT NULL,
            email      TEXT    NOT NULL,
            subject    TEXT    NOT NULL,
            message    TEXT    NOT NULL,
            is_read    INTEGER DEFAULT 0,
            created_at TEXT    DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS projects (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            title        TEXT    NOT NULL,
            category     TEXT    NOT NULL,
            description  TEXT,
            image_url    TEXT,
            image_file   TEXT,
            video_url    TEXT,
            video_file   TEXT,
            tags         TEXT,
            featured     INTEGER DEFAULT 0,
            created_at   TEXT    DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS admin_users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT    UNIQUE NOT NULL,
            password TEXT    NOT NULL
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS testimonials (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            role       TEXT,
            message    TEXT NOT NULL,
            avatar_url TEXT,
            rating     INTEGER DEFAULT 5,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Default admin
    admin_username = os.getenv('ADMIN_USERNAME', 'siwelbryle')
    admin_password = os.getenv('ADMIN_PASSWORD', 'Admin@2026')
    default_pass   = hashlib.sha256(admin_password.encode()).hexdigest()
    cur.execute(
        'INSERT OR IGNORE INTO admin_users (username, password) VALUES (?,?)',
        (admin_username, default_pass)
    )

    # Add new columns if upgrading from old schema
    existing_cols = [
        row[1] for row in
        cur.execute("PRAGMA table_info(projects)").fetchall()
    ]
    for col, typedef in [
        ('image_file', 'TEXT'),
        ('video_file', 'TEXT'),
    ]:
        if col not in existing_cols:
            cur.execute(f'ALTER TABLE projects ADD COLUMN {col} {typedef}')

    # Seed projects
    cur.execute('SELECT COUNT(*) FROM projects')
    if cur.fetchone()[0] == 0:
        seeds = [
            ('Cinematic Brand Film',   'video',  'High-impact brand story film with professional color grading.',
             'https://images.unsplash.com/photo-1574717024653-61fd2cf4d44d?w=600', '', 1),
            ('VFX Particle Storm',     'vfx',    'Advanced particle simulation and compositing for a music video.',
             'https://images.unsplash.com/photo-1550745165-9bc0b252726f?w=600',   '', 1),
            ('YouTube Channel Growth', 'social', 'Grew a gaming channel from 0 to 50K subscribers in 6 months.',
             'https://images.unsplash.com/photo-1611162616305-c69b3fa7fbe0?w=600','', 1),
            ('Motion Title Sequence',  'motion', 'Custom animated title sequence for a documentary series.',
             'https://images.unsplash.com/photo-1635070041078-e363dbe005cb?w=600','', 0),
            ('TikTok Viral Campaign',  'social', 'Content strategy that generated 2M+ views across 10 videos.',
             'https://images.unsplash.com/photo-1596558450255-7c0b7be9d56a?w=600','', 1),
            ('3D Logo Reveal',         'vfx',    'Cinematic 3D logo animation with light leaks and particles.',
             'https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=600','', 1),
        ]
        cur.executemany('''
            INSERT INTO projects (title, category, description, image_url, tags, featured)
            VALUES (?,?,?,?,?,?)
        ''', seeds)

    # Seed testimonials
    cur.execute('SELECT COUNT(*) FROM testimonials')
    if cur.fetchone()[0] == 0:
        cur.executemany('''
            INSERT INTO testimonials (name, role, message, rating)
            VALUES (?,?,?,?)
        ''', [
            ('Alex Martinez',  'YouTuber – 200K Subscribers',
             'Siwel transformed my channel! My videos went from 500 to 50,000 views within two months.', 5),
            ('Priya Sharma',   'E-commerce Brand Owner',
             'The product videos Siwel created boosted our conversion rate by 40%.', 5),
            ('Kwame Asante',   'Music Artist',
             'The VFX work on my music video was absolutely mind-blowing. People thought I had a Hollywood budget.', 5),
            ('Sofia Renault',  'Lifestyle Influencer',
             "My Instagram grew by 20K followers in 3 months with Siwel's strategy.", 5),
            ('Jordan Lee',     'Podcast Creator',
             'Siwel edited 30 episodes for me and every single one was perfect.', 5),
        ])

    conn.commit()
    conn.close()
    print("[✓] Database ready.")


# ─────────────────────────────────────────────
# File upload helpers
# ─────────────────────────────────────────────
def allowed_file(filename, allowed_set):
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in allowed_set
    )


def secure_unique_filename(original_filename):
    """Return a UUID-based safe filename preserving the extension."""
    ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else 'bin'
    return f"{uuid.uuid4().hex}.{ext}"


def save_uploaded_file(file_obj, sub_folder, allowed_set, max_bytes):
    """
    Validate and save an uploaded FileStorage object.
    Returns (saved_filename, error_string_or_None).
    """
    if not file_obj or file_obj.filename == '':
        return None, None                       # no file chosen – that's OK

    filename = file_obj.filename
    if not allowed_file(filename, allowed_set):
        exts = ', '.join(sorted(allowed_set))
        return None, f"File type not allowed. Accepted: {exts}"

    # Read into memory to check size
    data = file_obj.read()
    if len(data) > max_bytes:
        mb = max_bytes // (1024 * 1024)
        return None, f"File too large. Maximum size: {mb} MB"

    safe_name = secure_unique_filename(filename)
    dest_dir  = os.path.join(app.config['UPLOAD_FOLDER'], sub_folder)
    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, safe_name)

    with open(dest_path, 'wb') as f:
        f.write(data)

    return f"{sub_folder}/{safe_name}", None


def delete_upload(relative_path):
    """Delete a file from the uploads folder (best-effort)."""
    if not relative_path:
        return
    full = os.path.join(app.config['UPLOAD_FOLDER'], relative_path)
    try:
        if os.path.exists(full):
            os.remove(full)
    except OSError:
        pass


def project_image_src(project):
    """Return the best available image src for a project row."""
    if project['image_file']:
        return url_for('uploaded_file', filename=project['image_file'])
    if project['image_url']:
        return project['image_url']
    return url_for('static', filename='images/placeholder.png')


def project_video_src(project):
    """Return the best available video src for a project row."""
    if project['video_file']:
        return url_for('uploaded_file', filename=project['video_file'])
    return project['video_url'] or ''


# ─────────────────────────────────────────────
# Serve uploaded files
# ─────────────────────────────────────────────
@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


# ─────────────────────────────────────────────
# Auth
# ─────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_logged_in' not in session:
            flash('Please log in first.', 'warning')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated


# ─────────────────────────────────────────────
# Public routes
# ─────────────────────────────────────────────
@app.route('/')
def index():
    conn         = get_db()
    projects     = conn.execute(
        'SELECT * FROM projects ORDER BY featured DESC, created_at DESC'
    ).fetchall()
    testimonials = conn.execute(
        'SELECT * FROM testimonials ORDER BY created_at DESC'
    ).fetchall()
    conn.close()
    return render_template(
        'index.html',
        projects=projects,
        testimonials=testimonials,
        project_image_src=project_image_src,
        project_video_src=project_video_src,
    )


@app.route('/contact', methods=['POST'])
def contact():
    name    = request.form.get('name',    '').strip()
    email   = request.form.get('email',   '').strip()
    subject = request.form.get('subject', '').strip()
    message = request.form.get('message', '').strip()

    if not all([name, email, subject, message]):
        return jsonify({'status': 'error', 'message': 'All fields are required.'}), 400
    if '@' not in email:
        return jsonify({'status': 'error', 'message': 'Invalid email address.'}), 400

    conn = get_db()
    conn.execute(
        'INSERT INTO contacts (name, email, subject, message) VALUES (?,?,?,?)',
        (name, email, subject, message)
    )
    conn.commit()
    conn.close()
    return jsonify({'status': 'success', 'message': "Message sent! I'll reply within 24 hours. 🚀"})


@app.route('/projects')
def get_projects():
    category = request.args.get('category', 'all')
    conn     = get_db()
    if category == 'all':
        rows = conn.execute(
            'SELECT * FROM projects ORDER BY featured DESC, created_at DESC'
        ).fetchall()
    else:
        rows = conn.execute(
            'SELECT * FROM projects WHERE category=? ORDER BY featured DESC, created_at DESC',
            (category,)
        ).fetchall()
    conn.close()

    result = []
    for r in rows:
        d = dict(r)
        d['image_src'] = project_image_src(r)
        d['video_src'] = project_video_src(r)
        result.append(d)
    return jsonify(result)


# ─────────────────────────────────────────────
# Admin – auth
# ─────────────────────────────────────────────
@app.route('/admin')
def admin_root():
    return redirect(url_for('admin_dashboard') if 'admin_logged_in' in session
                    else url_for('admin_login'))


@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if 'admin_logged_in' in session:
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        hashed   = hashlib.sha256(password.encode()).hexdigest()

        conn  = get_db()
        admin = conn.execute(
            'SELECT * FROM admin_users WHERE username=? AND password=?',
            (username, hashed)
        ).fetchone()
        conn.close()

        if admin:
            session.permanent          = True
            session['admin_logged_in'] = True
            session['admin_username']  = username
            flash(f'Welcome back, {username}! 👋', 'success')
            return redirect(url_for('admin_dashboard'))
        flash('Invalid username or password.', 'danger')

    return render_template('login.html')


@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('admin_login'))


# ─────────────────────────────────────────────
# Admin – dashboard
# ─────────────────────────────────────────────
@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    conn         = get_db()
    projects     = conn.execute('SELECT * FROM projects     ORDER BY created_at DESC').fetchall()
    contacts     = conn.execute('SELECT * FROM contacts     ORDER BY created_at DESC').fetchall()
    testimonials = conn.execute('SELECT * FROM testimonials ORDER BY created_at DESC').fetchall()
    stats = {
        'total_projects':     conn.execute('SELECT COUNT(*) FROM projects').fetchone()[0],
        'total_messages':     conn.execute('SELECT COUNT(*) FROM contacts').fetchone()[0],
        'unread_messages':    conn.execute('SELECT COUNT(*) FROM contacts WHERE is_read=0').fetchone()[0],
        'total_testimonials': conn.execute('SELECT COUNT(*) FROM testimonials').fetchone()[0],
    }
    conn.close()
    return render_template(
        'admin.html',
        projects=projects,
        contacts=contacts,
        testimonials=testimonials,
        stats=stats,
        project_image_src=project_image_src,
        project_video_src=project_video_src,
    )


# ─────────────────────────────────────────────
# Admin – projects CRUD
# ─────────────────────────────────────────────
@app.route('/admin/project/add', methods=['POST'])
@login_required
def add_project():
    title       = request.form.get('title',       '').strip()
    category    = request.form.get('category',    '').strip()
    description = request.form.get('description', '').strip()
    image_url   = request.form.get('image_url',   '').strip()
    video_url   = request.form.get('video_url',   '').strip()
    tags        = request.form.get('tags',         '').strip()
    featured    = 1 if request.form.get('featured') else 0

    if not title or not category:
        flash('Title and category are required.', 'danger')
        return redirect(url_for('admin_dashboard'))

    # ── Handle image upload ──
    image_file = None
    img_file_obj = request.files.get('image_file')
    if img_file_obj and img_file_obj.filename:
        saved, err = save_uploaded_file(
            img_file_obj, 'images', ALLOWED_IMAGES, MAX_IMAGE_SIZE
        )
        if err:
            flash(f'Image error: {err}', 'danger')
            return redirect(url_for('admin_dashboard'))
        image_file = saved

    # ── Handle video upload ──
    video_file = None
    vid_file_obj = request.files.get('video_file')
    if vid_file_obj and vid_file_obj.filename:
        saved, err = save_uploaded_file(
            vid_file_obj, 'videos', ALLOWED_VIDEOS, MAX_VIDEO_SIZE
        )
        if err:
            flash(f'Video error: {err}', 'danger')
            return redirect(url_for('admin_dashboard'))
        video_file = saved

    conn = get_db()
    conn.execute('''
        INSERT INTO projects
            (title, category, description, image_url, image_file,
             video_url, video_file, tags, featured)
        VALUES (?,?,?,?,?,?,?,?,?)
    ''', (title, category, description,
          image_url, image_file,
          video_url, video_file,
          tags, featured))
    conn.commit()
    conn.close()
    flash(f'Project "{title}" added successfully! ✅', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/project/delete/<int:pid>', methods=['POST'])
@login_required
def delete_project(pid):
    conn    = get_db()
    project = conn.execute('SELECT * FROM projects WHERE id=?', (pid,)).fetchone()
    if project:
        delete_upload(project['image_file'])
        delete_upload(project['video_file'])
        conn.execute('DELETE FROM projects WHERE id=?', (pid,))
        conn.commit()
    conn.close()
    flash('Project deleted.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/project/toggle-featured/<int:pid>', methods=['POST'])
@login_required
def toggle_featured(pid):
    conn = get_db()
    row  = conn.execute('SELECT featured FROM projects WHERE id=?', (pid,)).fetchone()
    if row:
        new = 0 if row['featured'] else 1
        conn.execute('UPDATE projects SET featured=? WHERE id=?', (new, pid))
        conn.commit()
        conn.close()
        return jsonify({'status': 'ok', 'featured': new})
    conn.close()
    return jsonify({'status': 'error'}), 404


# ─────────────────────────────────────────────
# Admin – upload API (AJAX single file)
# ─────────────────────────────────────────────
@app.route('/admin/upload/image', methods=['POST'])
@login_required
def upload_image_api():
    f = request.files.get('file')
    if not f:
        return jsonify({'error': 'No file received.'}), 400
    saved, err = save_uploaded_file(f, 'images', ALLOWED_IMAGES, MAX_IMAGE_SIZE)
    if err:
        return jsonify({'error': err}), 400
    return jsonify({
        'url':      url_for('uploaded_file', filename=saved),
        'filename': saved
    })


@app.route('/admin/upload/video', methods=['POST'])
@login_required
def upload_video_api():
    f = request.files.get('file')
    if not f:
        return jsonify({'error': 'No file received.'}), 400
    saved, err = save_uploaded_file(f, 'videos', ALLOWED_VIDEOS, MAX_VIDEO_SIZE)
    if err:
        return jsonify({'error': err}), 400
    return jsonify({
        'url':      url_for('uploaded_file', filename=saved),
        'filename': saved
    })


# ─────────────────────────────────────────────
# Admin – contacts
# ─────────────────────────────────────────────
@app.route('/admin/contact/read/<int:cid>', methods=['POST'])
@login_required
def mark_read(cid):
    conn = get_db()
    conn.execute('UPDATE contacts SET is_read=1 WHERE id=?', (cid,))
    conn.commit()
    conn.close()
    return jsonify({'status': 'ok'})


@app.route('/admin/contact/delete/<int:cid>', methods=['POST'])
@login_required
def delete_contact(cid):
    conn = get_db()
    conn.execute('DELETE FROM contacts WHERE id=?', (cid,))
    conn.commit()
    conn.close()
    flash('Message deleted.', 'success')
    return redirect(url_for('admin_dashboard'))


# ─────────────────────────────────────────────
# Admin – testimonials
# ─────────────────────────────────────────────
@app.route('/admin/testimonial/add', methods=['POST'])
@login_required
def add_testimonial():
    name    = request.form.get('name',    '').strip()
    role    = request.form.get('role',    '').strip()
    message = request.form.get('message', '').strip()
    rating  = int(request.form.get('rating', 5))

    if not name or not message:
        flash('Name and message are required.', 'danger')
        return redirect(url_for('admin_dashboard'))

    conn = get_db()
    conn.execute(
        'INSERT INTO testimonials (name, role, message, rating) VALUES (?,?,?,?)',
        (name, role, message, rating)
    )
    conn.commit()
    conn.close()
    flash('Testimonial added! ✅', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/testimonial/delete/<int:tid>', methods=['POST'])
@login_required
def delete_testimonial(tid):
    conn = get_db()
    conn.execute('DELETE FROM testimonials WHERE id=?', (tid,))
    conn.commit()
    conn.close()
    flash('Testimonial deleted.', 'success')
    return redirect(url_for('admin_dashboard'))


# ─────────────────────────────────────────────
# Error handlers
# ─────────────────────────────────────────────
@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('500.html'), 500


@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': 'File too large. Max video size is 200 MB.'}), 413


# ─────────────────────────────────────────────
# Template filters
# ─────────────────────────────────────────────
@app.template_filter('datetime_format')
def datetime_format(value):
    try:
        return datetime.strptime(str(value), '%Y-%m-%d %H:%M:%S').strftime('%b %d, %Y')
    except Exception:
        return value or 'N/A'


# ─────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────
if __name__ == '__main__':
    print("=" * 52)
    print("  SIWEL BRYLE – Portfolio + Upload Server")
    print("=" * 52)
    init_db()
    print("  Portfolio  →  http://127.0.0.1:5000")
    print("  Admin      →  http://127.0.0.1:5000/admin/login")
    print("  Uploads    →  static/uploads/")
    print("=" * 52)
    app.run(debug=True, host='127.0.0.1', port=5000)