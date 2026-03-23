# licensing_server.py - سيرفر الترخيص باستخدام Flask
from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
from datetime import datetime, timedelta
import secrets
import sqlite3
import json
import os
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(32)

# تمكين CORS لجميع الطلبات
CORS(app, resources={
    r"/api/*": {
        "origins": "*",
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "X-API-Key"]
    }
})

# إعداد قاعدة البيانات SQLite (بدون SQLAlchemy لتجنب المشاكل)
DATABASE = 'licenses.db'

def get_db():
    """الحصول على اتصال بقاعدة البيانات"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """تهيئة قاعدة البيانات"""
    conn = get_db()
    cursor = conn.cursor()
    
    # إنشاء جدول التراخيص
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS licenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            license_key TEXT UNIQUE NOT NULL,
            script_name TEXT NOT NULL,
            customer_name TEXT,
            customer_email TEXT,
            server_ip TEXT,
            hardware_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP,
            is_active BOOLEAN DEFAULT 1,
            max_activations INTEGER DEFAULT 1,
            current_activations INTEGER DEFAULT 0,
            last_activated TIMESTAMP
        )
    ''')
    
    # إنشاء جدول سجلات التفعيل
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS activation_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            license_id INTEGER,
            server_ip TEXT,
            hardware_id TEXT,
            action TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT,
            message TEXT,
            FOREIGN KEY (license_id) REFERENCES licenses (id)
        )
    ''')
    
    # إنشاء جدول الـ IP المحظورة
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS blacklisted_ips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ip_address TEXT UNIQUE NOT NULL,
            reason TEXT,
            banned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP
        )
    ''')
    
    # إنشاء ترخيص تجريبي إذا لم يكن موجوداً
    cursor.execute("SELECT COUNT(*) as count FROM licenses")
    count = cursor.fetchone()['count']
    
    if count == 0:
        demo_key = 'DEMO-' + secrets.token_hex(16).upper()
        cursor.execute('''
            INSERT INTO licenses (license_key, script_name, customer_name, customer_email, expires_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (demo_key, 'Demo Script', 'Demo User', 'demo@example.com', 
              (datetime.now() + timedelta(days=7)).isoformat()))
        print(f"✅ تم إنشاء ترخيص تجريبي: {demo_key}")
    
    conn.commit()
    conn.close()
    print("✅ قاعدة البيانات جاهزة!")

# ==================== AUTHENTICATION DECORATOR ====================
def require_api_key(f):
    """مصادقة API Key"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')
        if not api_key or api_key != app.config['SECRET_KEY']:
            return jsonify({'error': 'Invalid API key'}), 401
        return f(*args, **kwargs)
    return decorated_function

# ==================== API ENDPOINTS ====================
@app.route('/api/validate', methods=['POST', 'OPTIONS'])
def validate_license():
    """التحقق من صحة الترخيص"""
    if request.method == 'OPTIONS':
        return '', 200
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({'valid': False, 'error': 'No data provided'}), 400
            
        license_key = data.get('license_key')
        server_ip = data.get('server_ip')
        hardware_id = data.get('hardware_id')
        script_name = data.get('script_name')
        
        print(f"🔍 التحقق من الترخيص: {license_key} - IP: {server_ip}")
        
        conn = get_db()
        cursor = conn.cursor()
        
        # التحقق من حظر IP
        cursor.execute('SELECT * FROM blacklisted_ips WHERE ip_address = ? AND (expires_at IS NULL OR expires_at > datetime("now"))', 
                      (server_ip,))
        blacklisted = cursor.fetchone()
        
        if blacklisted:
            return jsonify({
                'valid': False,
                'error': 'Your IP has been banned',
                'reason': blacklisted['reason']
            }), 403
        
        # البحث عن الترخيص
        cursor.execute('SELECT * FROM licenses WHERE license_key = ?', (license_key,))
        license_obj = cursor.fetchone()
        
        if not license_obj:
            return jsonify({
                'valid': False,
                'error': 'Invalid license key'
            }), 404
        
        # التحقق من صلاحية الترخيص
        if not license_obj['is_active']:
            return jsonify({
                'valid': False,
                'error': 'License is deactivated'
            }), 403
        
        # التحقق من انتهاء الصلاحية
        if license_obj['expires_at']:
            expires_at = datetime.fromisoformat(license_obj['expires_at'])
            if expires_at < datetime.now():
                return jsonify({
                    'valid': False,
                    'error': 'License has expired',
                    'expired': True
                }), 403
        
        # التحقق من IP (إذا كان محدداً)
        if license_obj['server_ip'] and license_obj['server_ip'] != server_ip:
            return jsonify({
                'valid': False,
                'error': 'License locked to different server IP',
                'required_ip': license_obj['server_ip']
            }), 403
        
        # تحديث آخر تفعيل
        cursor.execute('''
            UPDATE licenses SET last_activated = CURRENT_TIMESTAMP 
            WHERE id = ?
        ''', (license_obj['id'],))
        
        # تسجيل النشاط
        cursor.execute('''
            INSERT INTO activation_logs (license_id, server_ip, hardware_id, action, status, message)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (license_obj['id'], server_ip, hardware_id, 'validate', 'success', 
              f'License validated for {script_name}'))
        
        conn.commit()
        conn.close()
        
        # حساب الوقت المتبقي
        remaining_days = None
        if license_obj['expires_at']:
            expires_at = datetime.fromisoformat(license_obj['expires_at'])
            remaining = (expires_at - datetime.now()).days
            remaining_days = max(0, remaining)
        
        return jsonify({
            'valid': True,
            'license_key': license_obj['license_key'],
            'script_name': license_obj['script_name'],
            'customer_name': license_obj['customer_name'],
            'expires_at': license_obj['expires_at'],
            'remaining_days': remaining_days,
            'is_trial': bool(remaining_days and remaining_days <= 7),
            'features': {
                'max_players': 64,
                'anti_cheat': True,
                'logging': True
            }
        })
        
    except Exception as e:
        print(f"❌ خطأ: {e}")
        return jsonify({'valid': False, 'error': str(e)}), 500

@app.route('/api/activate', methods=['POST', 'OPTIONS'])
@require_api_key
def activate_license():
    """تفعيل ترخيص جديد"""
    if request.method == 'OPTIONS':
        return '', 200
    
    try:
        data = request.get_json()
        license_key = data.get('license_key')
        script_name = data.get('script_name', 'Protected Script')
        customer_name = data.get('customer_name')
        customer_email = data.get('customer_email')
        server_ip = data.get('server_ip')
        expiry_days = data.get('expiry_days', 365)
        
        conn = get_db()
        cursor = conn.cursor()
        
        # التحقق من وجود الترخيص
        cursor.execute('SELECT * FROM licenses WHERE license_key = ?', (license_key,))
        existing = cursor.fetchone()
        
        if existing:
            return jsonify({'error': 'License already exists'}), 400
        
        # حساب تاريخ الانتهاء
        expires_at = None
        if expiry_days > 0:
            expires_at = (datetime.now() + timedelta(days=expiry_days)).isoformat()
        
        # إنشاء ترخيص جديد
        cursor.execute('''
            INSERT INTO licenses (license_key, script_name, customer_name, customer_email, server_ip, expires_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (license_key, script_name, customer_name, customer_email, server_ip, expires_at))
        
        license_id = cursor.lastrowid
        
        # تسجيل التفعيل
        cursor.execute('''
            INSERT INTO activation_logs (license_id, server_ip, action, status, message)
            VALUES (?, ?, ?, ?, ?)
        ''', (license_id, server_ip, 'activate', 'success', 'License activated'))
        
        conn.commit()
        
        # جلب الترخيص الجديد
        cursor.execute('SELECT * FROM licenses WHERE id = ?', (license_id,))
        new_license = cursor.fetchone()
        conn.close()
        
        return jsonify({
            'success': True,
            'license': {
                'id': new_license['id'],
                'license_key': new_license['license_key'],
                'script_name': new_license['script_name'],
                'customer_name': new_license['customer_name'],
                'customer_email': new_license['customer_email'],
                'server_ip': new_license['server_ip'],
                'expires_at': new_license['expires_at'],
                'is_active': bool(new_license['is_active'])
            }
        })
        
    except Exception as e:
        print(f"❌ خطأ: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/check', methods=['GET'])
def check_license_status():
    """التحقق من حالة الترخيص"""
    try:
        license_key = request.args.get('license_key')
        
        if not license_key:
            return jsonify({'error': 'License key required'}), 400
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM licenses WHERE license_key = ?', (license_key,))
        license_obj = cursor.fetchone()
        conn.close()
        
        if not license_obj:
            return jsonify({'exists': False})
        
        return jsonify({
            'exists': True,
            'is_active': bool(license_obj['is_active']),
            'expires_at': license_obj['expires_at'],
            'script_name': license_obj['script_name'],
            'customer_name': license_obj['customer_name']
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
@require_api_key
def get_stats():
    """إحصائيات النظام"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) as count FROM licenses')
        total_licenses = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM licenses WHERE is_active = 1')
        active_licenses = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM licenses WHERE expires_at < datetime("now")')
        expired_licenses = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM activation_logs')
        total_activations = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM blacklisted_ips WHERE expires_at IS NULL OR expires_at > datetime("now")')
        blacklisted_ips = cursor.fetchone()['count']
        
        # التراخيص المنتهية قريباً
        cursor.execute('''
            SELECT COUNT(*) as count FROM licenses 
            WHERE expires_at BETWEEN datetime("now") AND datetime("now", "+7 days")
            AND is_active = 1
        ''')
        soon_expiring = cursor.fetchone()['count']
        
        conn.close()
        
        return jsonify({
            'total_licenses': total_licenses,
            'active_licenses': active_licenses,
            'expired_licenses': expired_licenses,
            'total_activations': total_activations,
            'blacklisted_ips': blacklisted_ips,
            'soon_expiring': soon_expiring
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/licenses', methods=['GET'])
@require_api_key
def get_licenses():
    """جلب قائمة التراخيص"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM licenses ORDER BY created_at DESC LIMIT 50')
        licenses = cursor.fetchall()
        conn.close()
        
        return jsonify({
            'licenses': [dict(license) for license in licenses]
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/blacklist', methods=['POST'])
@require_api_key
def blacklist_ip():
    """حظر IP"""
    try:
        data = request.get_json()
        ip_address = data.get('ip_address')
        reason = data.get('reason', 'Violation detected')
        duration_days = data.get('duration_days', 30)
        
        expires_at = (datetime.now() + timedelta(days=duration_days)).isoformat()
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO blacklisted_ips (ip_address, reason, expires_at)
            VALUES (?, ?, ?)
        ''', (ip_address, reason, expires_at))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': f'IP {ip_address} blacklisted'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== الصفحة الرئيسية ====================
@app.route('/')
def index():
    """الصفحة الرئيسية"""
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Licensing Server - FiveM Obfuscator</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                text-align: center;
                padding: 50px;
            }
            .container {
                max-width: 800px;
                margin: 0 auto;
                background: rgba(0,0,0,0.5);
                padding: 30px;
                border-radius: 20px;
            }
            h1 { color: #ffd89b; }
            .status { 
                background: #00ff00; 
                color: black; 
                padding: 10px;
                border-radius: 10px;
                display: inline-block;
            }
            .api-info {
                text-align: left;
                background: rgba(0,0,0,0.3);
                padding: 20px;
                border-radius: 10px;
                margin-top: 20px;
            }
            code {
                background: #000;
                padding: 2px 5px;
                border-radius: 5px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🔒 FiveM Licensing Server</h1>
            <p>سيرفر الترخيص يعمل بنجاح ✅</p>
            <div class="status">🟢 ONLINE</div>
            
            <div class="api-info">
                <h3>📡 API Endpoints:</h3>
                <ul>
                    <li><code>POST /api/validate</code> - التحقق من الترخيص</li>
                    <li><code>POST /api/activate</code> - تفعيل ترخيص جديد</li>
                    <li><code>GET /api/check</code> - التحقق من حالة الترخيص</li>
                    <li><code>GET /api/stats</code> - إحصائيات النظام</li>
                    <li><code>GET /api/licenses</code> - قائمة التراخيص</li>
                </ul>
                
                <h3>🔑 API Key:</h3>
                <p><code>{{ api_key }}</code></p>
                <p style="font-size: 12px; color: #ffd89b;">⚠️ احفظ هذا المفتاح في مكان آمن!</p>
            </div>
        </div>
    </body>
    </html>
    ''', api_key=app.config['SECRET_KEY'])

# ==================== تشغيل السيرفر ====================
if __name__ == '__main__':
    # تهيئة قاعدة البيانات
    init_db()
    
    print("\n" + "="*50)
    print("🔒 FiveM Licensing Server")
    print("="*50)
    print(f"🌐 Server running on: http://localhost:5000")
    print(f"🔑 API Key: {app.config['SECRET_KEY']}")
    print("="*50)
    print("\n✅ السيرفر جاهز للعمل!\n")
    
    # تشغيل السيرفر
    app.run(host='0.0.0.0', port=5000, debug=True)