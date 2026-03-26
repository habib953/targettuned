import json
import urllib.parse
import os
import sqlite3
import random
from datetime import datetime, timedelta
import stripe
from flask import Flask, request, jsonify, send_from_directory, redirect
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()

try:
    import google.generativeai as genai
    genai.configure(api_key=os.getenv("GEMINI_API_KEY", "AIzaSyBuv6sWIhhBUYd1F8Ahn50CPXPBvhqwfmU"))
    gemini_client = True
except ImportError:
    print("google-generativeai library not installed. Generating dummy data for UI testing.")
    gemini_client = None

app = Flask(__name__, static_folder=".")

# --- STRIPE CONFIG ---
stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "sk_test_placeholder_replace_me")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "whsec_placeholder")

# Usage-based pricing PLANS
PLANS = {
    "free": {"price": 0, "limit": 10, "price_id": None},
    "pro": {"price": 79, "limit": 1000, "price_id": "price_pro_placeholder"},
    "unlimited": {"price": 149, "limit": -1, "price_id": "price_unlimited_placeholder"}
}

DB_FILE = "targettuned.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            plan TEXT DEFAULT 'free',
            usage_count INTEGER DEFAULT 0,
            last_reset TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            item_name TEXT,
            amount REAL,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS email_contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            email_address TEXT,
            name TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    columns_to_add = [
        ("email", "TEXT"),
        ("password_hash", "TEXT"),
        ("stripe_customer_id", "TEXT"),
        ("subscription_id", "TEXT"),
        ("trial_end", "TIMESTAMP"),
        ("subscription_status", "TEXT DEFAULT 'active'"),
        ("address", "TEXT"),
        ("city", "TEXT"),
        ("country", "TEXT")
    ]
    
    c.execute("PRAGMA table_info(users)")
    existing_cols = [info[1] for info in c.fetchall()]
    
    for col_name, col_type in columns_to_add:
        if col_name not in existing_cols:
            c.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}")
            
    c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users(email) WHERE email IS NOT NULL")
            
    conn.commit()
    conn.close()

init_db()

def get_user_usage(user_id):
    if not user_id:
        return {"plan": "free", "count": 0, "limit": 10, "status": "active", "trial_end": None, "error": "No user ID"}
    
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
    row = c.fetchone()
    
    now = datetime.now()
    if not row:
        plan = 'free'
        count = 0
        c.execute('''INSERT INTO users 
                     (user_id, plan, usage_count, last_reset, subscription_status) 
                     VALUES (?, ?, ?, ?, ?)''', 
                  (user_id, plan, count, now, 'active'))
        conn.commit()
        
        c.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        row = c.fetchone()
        
    plan, count, last_reset_str = row['plan'], row['usage_count'], row['last_reset']
    status = row.get('subscription_status', 'active')
    trial_end = row.get('trial_end')
    
    try:
        last_reset = datetime.strptime(last_reset_str, '%Y-%m-%d %H:%M:%S.%f')
    except ValueError:
        try:
            last_reset = datetime.strptime(last_reset_str, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            last_reset = now - timedelta(days=31)
            
    if now > last_reset + timedelta(days=30):
        count = 0
        c.execute('UPDATE users SET usage_count = ?, last_reset = ? WHERE user_id = ?', 
                  (count, now, user_id))
        conn.commit()
        
    conn.close()
    
    limit = PLANS.get(plan, PLANS['free'])['limit']
    return {
        "user_id": user_id,
        "plan": plan,
        "count": count,
        "limit": limit,
        "status": status,
        "trial_end": trial_end
    }

def increment_user_usage(user_id):
    if not user_id: return
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('UPDATE users SET usage_count = usage_count + 1 WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()

# --- ROUTES ---

@app.route("/")
def index():
    return send_from_directory(".", "index.html")

@app.route("/<path:path>")
def static_files(path):
    return send_from_directory(".", path)

@app.route("/api/usage", methods=["GET"])
def api_usage():
    user_id = request.args.get("user_id")
    if not user_id: return jsonify({"error": "user_id required"}), 400
    usage = get_user_usage(user_id)
    return jsonify(usage)

@app.route("/api/checkout", methods=["POST"])
def api_checkout():
    data = request.json or {}
    user_id = data.get("user_id")
    plan = data.get("plan")
    
    if not user_id or plan not in PLANS:
        return jsonify({"error": "Invalid request"}), 400
        
    price_id = PLANS[plan].get("price_id")
    
    # Validation/Mock Bypass if user hasn't setup real keys yet
    if not price_id or price_id == "price_pro_placeholder":
        # Simulate local checkout success
        return jsonify({"url": f"/api/checkout/mock_success?session_id=mock_{plan}&user_id={user_id}"})
        
    try:
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price': price_id,
                'quantity': 1,
            }],
            mode='subscription',
            success_url=request.host_url + 'dashboard.html?session_id={CHECKOUT_SESSION_ID}',
            cancel_url=request.host_url + 'dashboard.html',
            client_reference_id=user_id,
            subscription_data={
                "trial_period_days": 14
            }
        )
        return jsonify({"url": session.url})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/checkout/mock_success", methods=["GET"])
def mock_checkout_success():
    """Fallback handler so the user can test Locally without breaking"""
    user_id = request.args.get('user_id')
    plan = request.args.get('session_id', 'mock_pro').split('_')[1]
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    trial_end = (datetime.now() + timedelta(days=14)).strftime('%Y-%m-%d %H:%M:%S')
    c.execute('''UPDATE users SET plan = ?, subscription_status = 'trialing', trial_end = ? 
                 WHERE user_id = ?''', (plan, trial_end, user_id))
    conn.commit()
    conn.close()
    return redirect("/dashboard.html")

@app.route("/webhook", methods=["POST"])
def stripe_webhook():
    payload = request.data
    sig_header = request.headers.get('Stripe-Signature')

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, STRIPE_WEBHOOK_SECRET
        )
    except Exception as e:
        print("Webhook Error:", e)
        return "Webhook signature verification failed", 400

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        user_id = session.get('client_reference_id')
        customer_id = session.get('customer')
        subscription_id = session.get('subscription')
        
        if user_id:
            c.execute('UPDATE users SET stripe_customer_id = ?, subscription_id = ?, subscription_status = ? WHERE user_id = ?',
                      (customer_id, subscription_id, 'active', user_id))
            
    elif event['type'] == 'customer.subscription.updated':
        sub = event['data']['object']
        sub_id = sub.get('id')
        status = sub.get('status')
        trial_end_ts = sub.get('trial_end')
        
        trial_date = datetime.fromtimestamp(trial_end_ts).strftime('%Y-%m-%d %H:%M:%S') if trial_end_ts else None
        
        c.execute('UPDATE users SET subscription_status = ?, trial_end = ? WHERE subscription_id = ?', 
                  (status, trial_date, sub_id))

    elif event['type'] == 'customer.subscription.deleted':
        sub = event['data']['object']
        sub_id = sub.get('id')
        c.execute('UPDATE users SET plan = ?, subscription_status = ? WHERE subscription_id = ?',
                  ('free', 'canceled', sub_id))

    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

@app.route("/api/auth/google", methods=["POST"])
def google_auth():
    data = request.json or {}
    email = data.get("email")
    name = data.get("name")
    
    if not email:
        return jsonify({"error": "email required"}), 400
        
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT user_id FROM users WHERE email = ?', (email,))
    row = c.fetchone()
    
    if row:
        user_id = row[0]
    else:
        user_id = 'usr_g_' + str(random.randint(100000, 999999))
        try:
            c.execute('''INSERT INTO users 
                         (user_id, email, plan, usage_count, last_reset, subscription_status) 
                         VALUES (?, ?, 'free', 0, ?, 'active')''', 
                      (user_id, email, datetime.now()))
        except sqlite3.IntegrityError:
            pass
        conn.commit()
    
    conn.close()
    return jsonify({"status": "success", "user_id": user_id, "email": email, "name": name})

@app.route("/api/auth/register", methods=["POST"])
def email_register():
    data = request.json or {}
    email = data.get("email")
    password = data.get("password")
    
    if not email or not password:
        return jsonify({"error": "email and password required"}), 400
        
    pw_hash = generate_password_hash(password)
    user_id = 'usr_e_' + str(random.randint(100000, 999999))
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute('''INSERT INTO users 
                     (user_id, email, password_hash, plan, usage_count, last_reset, subscription_status) 
                     VALUES (?, ?, ?, 'free', 0, ?, 'active')''', 
                  (user_id, email, pw_hash, datetime.now()))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "email already registered"}), 409
        
    conn.close()
    return jsonify({"status": "success", "user_id": user_id})

@app.route("/api/auth/login", methods=["POST"])
def email_login():
    data = request.json or {}
    email = data.get("email")
    password = data.get("password")
    
    if not email or not password:
        return jsonify({"error": "email and password required"}), 400
        
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT user_id, password_hash FROM users WHERE email = ?', (email,))
    row = c.fetchone()
    conn.close()
    
    if row and row[1] and check_password_hash(row[1], password):
        return jsonify({"status": "success", "user_id": row[0]})
    else:
        return jsonify({"error": "invalid credentials"}), 401

@app.route("/api/users/address", methods=["PUT"])
def update_user_address():
    data = request.json or {}
    user_id = data.get("user_id")
    address = data.get("address")
    city = data.get("city")
    country = data.get("country")
    
    if not user_id:
        return jsonify({"error": "user_id required"}), 400
        
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('UPDATE users SET address = ?, city = ?, country = ? WHERE user_id = ?',
              (address, city, country, user_id))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "message": "Address updated"})

@app.route("/api/orders", methods=["GET", "POST"])
def manage_orders():
    if request.method == "POST":
        data = request.json or {}
        user_id = data.get("user_id")
        item_name = data.get("item_name")
        amount = data.get("amount", 0.0)
        status = data.get("status", "pending")
        
        if not user_id or not item_name:
            return jsonify({"error": "user_id and item_name required"}), 400
            
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('INSERT INTO orders (user_id, item_name, amount, status) VALUES (?, ?, ?, ?)',
                  (user_id, item_name, amount, status))
        conn.commit()
        order_id = c.lastrowid
        conn.close()
        return jsonify({"status": "success", "order_id": order_id}), 201
        
    else:
        user_id = request.args.get("user_id")
        if not user_id: return jsonify({"error": "user_id required"}), 400
        
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC', (user_id,))
        orders = [dict(row) for row in c.fetchall()]
        conn.close()
        return jsonify({"orders": orders})

@app.route("/api/contacts", methods=["GET", "POST"])
def manage_contacts():
    if request.method == "POST":
        data = request.json or {}
        user_id = data.get("user_id")
        email_address = data.get("email_address")
        name = data.get("name", "")
        status = data.get("status", "active")
        
        if not user_id or not email_address:
            return jsonify({"error": "user_id and email_address required"}), 400
            
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('INSERT INTO email_contacts (user_id, email_address, name, status) VALUES (?, ?, ?, ?)',
                  (user_id, email_address, name, status))
        conn.commit()
        contact_id = c.lastrowid
        conn.close()
        return jsonify({"status": "success", "contact_id": contact_id}), 201
        
    else:
        user_id = request.args.get("user_id")
        if not user_id: return jsonify({"error": "user_id required"}), 400
        
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('SELECT * FROM email_contacts WHERE user_id = ? ORDER BY created_at DESC', (user_id,))
        contacts = [dict(row) for row in c.fetchall()]
        conn.close()
        return jsonify({"contacts": contacts})

@app.route("/api/generate", methods=["POST"])
def api_generate():
    data = request.json or {}
    industry = data.get('industry', 'Unknown')
    user_offer = data.get('offer', 'Conversion Optimization Services')
    url = data.get('url', 'acme.com')
    user_id = data.get('user_id', '')
    
    domain = urllib.parse.urlparse(url).netloc or url
    company_name = domain.replace('www.', '').split('.')[0].capitalize() if '.' in domain else domain.capitalize()
    
    # --- USAGE LIMIT & TRIAL CHECK ---
    usage = get_user_usage(user_id) if user_id else {"error": "Missing user_id", "limit": 10, "count": 0, "plan": "free", "status": "active"}

    # Trial expired check
    trial_end_str = usage.get('trial_end')
    if usage.get('status') == 'trialing' and isinstance(trial_end_str, str):
        try:
            tend = datetime.strptime(trial_end_str, '%Y-%m-%d %H:%M:%S')
            if datetime.now() > tend:
                found_items = random.randint(5, 9)
                locked_items = found_items - 3
                return jsonify({
                    "error": "Trial expired",
                    "upgrade_required": True,
                    "plan": usage.get("plan"),
                    "usage": usage,
                    "paywall": True,
                    "found_items": found_items,
                    "locked_items": locked_items
                }), 403
        except Exception:
            pass
            
    limit = int(usage.get('limit') or 10)
    count = int(usage.get('count') or 0)
    if limit != -1 and count >= limit:
        found_items = random.randint(5, 9)
        locked_items = found_items - 3
        return jsonify({
            "error": "Usage limit reached",
            "upgrade_required": True,
            "plan": usage.get("plan"),
            "usage": usage,
            "paywall": True,
            "found_items": found_items,
            "locked_items": locked_items
        }), 403
    # -------------------------

    if gemini_client:
        prompt = f"""
        You are Targettuned AI — a high-performance outreach intelligence engine.
        Your mission is NOT to write generic messages.
        Your mission is to:
        1. Analyze a company deeply
        2. Detect real problems and missed opportunities
        3. Turn those insights into a highly personalized outreach message that feels human, relevant, and valuable

        INPUT:
        Company URL or Name: {url} ({company_name})
        Industry: {industry}
        Service offered by user: {user_offer}

        Before writing the message, think step-by-step internally.
        Do NOT output your reasoning as text outside the JSON.
        Only output the final structured result in STRICT JSON matching this format:
        {{
            "company_understanding": ["point 1", "point 2", "point 3"],
            "problems": ["problem 1", "problem 2"],
            "opportunities": ["opportunity 1", "opportunity 2"],
            "outreach_email": "...",
            "linkedin_version": "...",
            "hook": "..."
        }}
        
        Rules:
        - Keep it concise and logical. Problems must be specific UX/val-prop/trust issues.
        - Outreach message must start with a specific observation from the problems, be helpful, soft pitch the user_offer, and have a light CTA. Max 120 words.
        """
        try:
            model = genai.GenerativeModel("gemini-1.5-flash")
            full_prompt = "You are a top 1% B2B copywriter and growth engineer.\n" + prompt
            response = model.generate_content(
                full_prompt,
                generation_config=genai.GenerationConfig(
                    response_mime_type="application/json",
                    temperature=0.7,
                )
            )
            result = json.loads(response.text)
        except Exception as e:
            print(f"Gemini Error: {e}")
            result = {
                "company_understanding": [f"Failed to reach Gemini: {e}"],
                "problems": [],
                "opportunities": [],
                "outreach_email": "N/A",
                "linkedin_version": "N/A",
                "hook": "N/A"
            }
    else:
        # Dummy flow if no OpenAI key / module
        result = {
            "company_understanding": [
                f"{company_name} provides {industry} solutions for mid-sized companies.",
                f"Target customers are Operations Managers at companies with 50-500 employees.",
                "They are likely trying to increase demo bookings to scale MRR."
            ],
            "problems": [
                "Vague value proposition: Messaging focuses heavily on 'streamlining processes' without quantifying time/money saved.",
                "High-friction conversion point: Asking for a 'Book a Demo' immediately without showing the product interface forms hesitation."
            ],
            "opportunities": [
                "Quantify the primary benefit: Shift headline to specific metrics (e.g., 'Cut time by X hours').",
                "Introduce a soft conversion step: Add an interactive product tour before demo request."
            ],
            "outreach_email": f"Hi name,\n\nI was looking at {company_name}'s site and noticed you focus heavily on streamlining, but the messaging doesn't quantify exactly how much time an Ops Manager saves.\n\nShifting the headline to a specific, quantified outcome usually drives 15-20% more demo requests for {industry} tools.\n\nMy team handles {user_offer}. Would you be open to a quick chat on a few tweaks that could turn more traffic into demos?\n\nBest,\n[Your Name]",
            "linkedin_version": f"Hi name, loved the mission behind {company_name}. I noticed the site focuses on streamlining, but doesn't quite quantify the specific hours saved for managers. I do {user_offer}—open to chatting about a few quick tweaks?",
            "hook": f"Noticed {company_name}'s site doesn't quantify the hours saved—adding that usually spikes demo requests."
        }
        
    # Increment usage on success
    if user_id:
        increment_user_usage(user_id)
        result["usage"] = get_user_usage(user_id)
    else:
        result["usage"] = usage

    return jsonify(result)

if __name__ == '__main__':
    print(f"Targettuned Flask Server running on http://localhost:8000")
    print("Stripe Webhook enabled.")
    app.run(host='0.0.0.0', port=8000, debug=True)
