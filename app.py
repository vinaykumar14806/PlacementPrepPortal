from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_from_directory
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "placement-prep-portal-secret-key"
DATABASE = "placement_portal.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            course TEXT DEFAULT 'BCA',
            semester TEXT DEFAULT '6th Semester',
            college TEXT DEFAULT 'DCRUST - IITM Murthal',
            target_role TEXT DEFAULT 'Full-Stack Developer',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            track TEXT NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            taken_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def login_required():
    return "user_id" in session


QUIZ_BANK = {
    "Full-Stack & Web Dev": [
        {"q": "Which HTML tag links an external CSS file?", "options": ["<style>", "<link>", "<script>", "<css>"], "ans": 1},
        {"q": "What does REST stand for in Web APIs?", "options": ["Representational State Transfer", "Remote Execution Standard", "Relational Server Tool", "Request State Transmission"], "ans": 0},
        {"q": "Which HTTP status code means 'Not Found'?", "options": ["200", "301", "404", "500"], "ans": 2},
        {"q": "In CSS Grid, which property defines columns?", "options": ["grid-columns", "grid-template-columns", "column-count", "flex-direction"], "ans": 1},
        {"q": "Which JS method converts a JSON string into an object?", "options": ["JSON.stringify()", "JSON.parse()", "JSON.convert()", "JSON.object()"], "ans": 1}
    ],
    "Core Java & OOP": [
        {"q": "Which OOP concept uses the same method name with different parameters?", "options": ["Encapsulation", "Abstraction", "Method Overloading", "Inheritance"], "ans": 2},
        {"q": "Which keyword is used to inherit a class in Java?", "options": ["implements", "inherits", "extends", "super"], "ans": 2},
        {"q": "Which Java collection stores unique elements only?", "options": ["ArrayList", "HashSet", "LinkedList", "Vector"], "ans": 1},
        {"q": "What is the default value of a boolean variable in Java?", "options": ["true", "false", "0", "null"], "ans": 1},
        {"q": "Which component executes Java bytecode?", "options": ["JDK", "JVM", "JRE", "JIT"], "ans": 1}
    ],
    "Python & SQL": [
        {"q": "Which SQL clause filters grouped records?", "options": ["WHERE", "ORDER BY", "HAVING", "GROUP BY"], "ans": 2},
        {"q": "In Flask, which function renders HTML from templates?", "options": ["send_file()", "render_template()", "redirect()", "jsonify()"], "ans": 1},
        {"q": "Which SQL command removes all rows without deleting table structure?", "options": ["DROP", "DELETE", "TRUNCATE", "REMOVE"], "ans": 2},
        {"q": "What data type does input() return in Python 3?", "options": ["int", "str", "float", "bool"], "ans": 1},
        {"q": "Which constraint uniquely identifies each record in SQL?", "options": ["FOREIGN KEY", "UNIQUE", "PRIMARY KEY", "CHECK"], "ans": 2}
    ],
    "IT Aptitude & HR": [
        {"q": "If a 120m train passes a pole in 6 seconds, what is its speed?", "options": ["60 km/hr", "72 km/hr", "54 km/hr", "80 km/hr"], "ans": 1},
        {"q": "Best way to answer 'Tell me about yourself' in an IT interview?", "options": ["Read resume line by line", "Present-Past-Future: Skills, Projects & Career Goal", "Only family background", "Say everything is in resume"], "ans": 1},
        {"q": "Find next number: 2, 6, 12, 20, 30, ?", "options": ["40", "42", "36", "44"], "ans": 1},
        {"q": "What if you don't know an answer in a technical interview?", "options": ["Guess randomly", "Stay silent", "Accept honestly and explain your approach", "Change topic"], "ans": 2},
        {"q": "Selling price is Rs 600 at 20% profit. What is cost price?", "options": ["Rs 480", "Rs 500", "Rs 520", "Rs 450"], "ans": 1}
    ]
}

INTERVIEW_QA = [
    {"role": "Full-Stack Developer", "q": "Explain Frontend, Backend, and Database.", "a": "Frontend is the UI (HTML, CSS, JS). Backend (Flask, Node.js, Java) handles logic, auth, and APIs. Database (SQLite, MySQL) stores structured data securely."},
    {"role": "Java Developer", "q": "Difference between JDK, JRE, and JVM?", "a": "JVM runs Java bytecode. JRE provides JVM + libraries to run apps. JDK includes JRE + compiler tools (javac) to develop apps."},
    {"role": "Python / Web Developer", "q": "Why hash passwords instead of plain text?", "a": "Hashing converts passwords into irreversible strings so actual passwords remain protected even if a database is exposed."},
    {"role": "Database / SQL", "q": "PRIMARY KEY vs FOREIGN KEY?", "a": "Primary Key uniquely identifies each row in its own table and cannot be NULL. Foreign Key links two tables by referencing another table's Primary Key."},
    {"role": "HR & Placement", "q": "Why should we hire you as a BCA fresher?", "a": "I have strong fundamentals in Full-Stack Web Development, Java, Python, and SQL, backed by real working projects like PlacementPrep Pro and Personal Expense Tracker."}
]


@app.route("/manifest.json")
def manifest():
    return send_from_directory("static", "manifest.json")


@app.route("/sw.js")
def sw():
    return send_from_directory("static/js", "sw.js")


@app.route("/")
def index():
    if login_required():
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if login_required():
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        full_name = request.form["full_name"].strip()
        username = request.form["username"].strip()
        password = request.form["password"]
        course = request.form["course"].strip()
        semester = request.form["semester"].strip()
        college = request.form["college"].strip()
        target_role = request.form["target_role"].strip()

        if len(username) < 3 or len(password) < 4:
            flash("Username must be 3+ chars and password 4+ chars.", "danger")
            return redirect(url_for("register"))

        conn = get_db()
        existing = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if existing:
            conn.close()
            flash("Username already taken. Choose another.", "danger")
            return redirect(url_for("register"))

        conn.execute(
            "INSERT INTO users (full_name, username, password, course, semester, college, target_role) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (full_name, username, generate_password_hash(password), course, semester, college, target_role)
        )
        conn.commit()
        conn.close()
        flash("Registration successful! Please login.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if login_required():
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["full_name"] = user["full_name"]
            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid username or password. Unauthorized access blocked.", "danger")
        return redirect(url_for("login"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out securely.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if not login_required():
        return redirect(url_for("login"))
    conn = get_db()
    if request.method == "POST":
        course = request.form["course"].strip()
        semester = request.form["semester"].strip()
        college = request.form["college"].strip()
        target_role = request.form["target_role"].strip()
        conn.execute(
            "UPDATE users SET course = ?, semester = ?, college = ?, target_role = ? WHERE id = ?",
            (course, semester, college, target_role, session["user_id"])
        )
        conn.commit()
        flash("Academic & Placement Profile updated!", "success")

    user = conn.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    results = conn.execute(
        "SELECT * FROM quiz_results WHERE user_id = ? ORDER BY taken_at DESC LIMIT 6",
        (session["user_id"],)
    ).fetchall()
    stats = conn.execute(
        "SELECT COUNT(*) as tests, COALESCE(SUM(score), 0) as pts, COALESCE(SUM(total), 0) as max_pts FROM quiz_results WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()
    conn.close()

    accuracy = round((stats["pts"] / stats["max_pts"]) * 100) if stats["max_pts"] > 0 else 0
    return render_template("dashboard.html", user=user, results=results, stats=stats, accuracy=accuracy, tracks=list(QUIZ_BANK.keys()))


@app.route("/practice", methods=["GET", "POST"])
def practice():
    if not login_required():
        return redirect(url_for("login"))
    selected_track = request.args.get("track", "Full-Stack & Web Dev")
    if selected_track not in QUIZ_BANK:
        selected_track = "Full-Stack & Web Dev"

    questions = QUIZ_BANK[selected_track]
    score_result = None

    if request.method == "POST":
        selected_track = request.form["track"]
        questions = QUIZ_BANK[selected_track]
        score = 0
        for idx, item in enumerate(questions):
            chosen = request.form.get(f"q_{idx}")
            if chosen is not None and int(chosen) == item["ans"]:
                score += 1
        conn = get_db()
        conn.execute(
            "INSERT INTO quiz_results (user_id, track, score, total) VALUES (?, ?, ?, ?)",
            (session["user_id"], selected_track, score, len(questions))
        )
        conn.commit()
        conn.close()
        score_result = {"score": score, "total": len(questions), "track": selected_track}
        flash(f"Test Submitted! Score: {score}/{len(questions)} in {selected_track}.", "success")

    return render_template("practice.html", tracks=list(QUIZ_BANK.keys()), selected_track=selected_track, questions=questions, score_result=score_result)


@app.route("/interview-prep")
def interview_prep():
    if not login_required():
        return redirect(url_for("login"))
    return render_template("interview_prep.html", qa_list=INTERVIEW_QA)


@app.route("/ai-mentor")
def ai_mentor():
    if not login_required():
        return redirect(url_for("login"))
    return render_template("ai_mentor.html")


@app.route("/api/mentor", methods=["POST"])
def mentor_reply():
    if not login_required():
        return jsonify({"reply": "Please login first."}), 401
    msg = request.json.get("message", "").lower()
    name = session.get("full_name", "Student")

    if any(k in msg for k in ["nervous", "fear", "hesitation", "dar", "scared", "confidence", "motivat"]):
        reply = (
            f"Listen {name}: Every great developer started as a nervous fresher! "
            "Interviewers look for clear logic, honesty, and willingness to learn—not memorized syntax. "
            "Practice 10 minutes daily in the Video Mock Room and explain your projects clearly. You've got this!"
        )
    elif any(k in msg for k in ["java", "oop", "jvm", "class", "object"]):
        reply = (
            "Java Tip: Revise the 4 pillars of OOP (Encapsulation, Inheritance, Polymorphism, Abstraction), "
            "ArrayList vs HashSet, Exception Handling, and JDK vs JRE vs JVM with real-world examples."
        )
    elif any(k in msg for k in ["web", "html", "css", "javascript", "react", "full stack", "fullstack"]):
        reply = (
            "Full-Stack Tip: Be ready to explain how Frontend (HTML/CSS/JS) sends requests to Backend (Flask/Node/Java), "
            "validates data, and stores it in SQL."
        )
    elif any(k in msg for k in ["sql", "database", "sqlite", "mysql", "query"]):
        reply = (
            "SQL Tip: Practice SELECT, WHERE, GROUP BY, HAVING, INNER vs LEFT JOIN, and Primary Key vs Foreign Key."
        )
    elif any(k in msg for k in ["resume", "project", "introduce", "yourself", "hr"]):
        reply = (
            f"For 'Tell me about yourself', {name}: 1) State your BCA degree & core tech stack (Full-Stack, Java, Python, SQL), "
            "2) Highlight your working projects (PlacementPrep Pro & Personal Expense Tracker), 3) Share your IT career goal."
        )
    else:
        reply = (
            f"Great question, {name}! Break every problem into Input, Logic, and Output. "
            "Ask me about 'Java', 'Full-Stack', 'SQL', 'Resume/HR', or 'Motivation' for specific coaching!"
        )
    return jsonify({"reply": reply})


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
