import fitz
import os
import re
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
import json
from functools import wraps
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from groq import Groq

# Load environment variables
load_dotenv(override=True)
api_key = os.getenv("GROQ_API_KEY")
smtp_email = os.getenv("SMTP_EMAIL", "your_email@gmail.com")
smtp_password = os.getenv("SMTP_PASSWORD", "your_password")
smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
smtp_port = int(os.getenv("SMTP_PORT", 587))

client = Groq(api_key=api_key) if api_key else None

# Initialize Flask app
app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///resume_analyzer.db"
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY") or secrets.token_hex(32)
db = SQLAlchemy(app)

UPLOAD_FOLDER = "uploads"
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# ==================== DATABASE MODELS ====================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), default="user", nullable=False)  # 'hr' or 'user'
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    email_confirmed = db.Column(db.Boolean, default=False)
    applications = db.relationship("Application", backref="candidate", lazy=True)
    jobs_created = db.relationship("JobPost", backref="creator", lazy=True)

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)


class JobPost(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    requirements = db.Column(db.Text, nullable=False)
    # new fields for filtering
    location = db.Column(db.String(200), nullable=True)
    company = db.Column(db.String(200), nullable=True)
    rounds = db.Column(db.String(500), nullable=True)
    whatsapp_link = db.Column(db.String(500), nullable=True)
    social_links = db.Column(db.Text, nullable=True)  # Store as pipe-separated links or descriptions
    hr_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    applications = db.relationship("Application", backref="job", lazy=True, cascade="all, delete-orphan")

    def get_applicant_count(self):
        return len(self.applications)


class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey("job_post.id"), nullable=False)
    resume_path = db.Column(db.String(500), nullable=False)
    ats_score = db.Column(db.Float, default=0)
    skill_match = db.Column(db.Float, default=0)
    matched_skills = db.Column(db.Text, default="")
    missing_keywords = db.Column(db.Text, default="")
    strengths = db.Column(db.Text, default="")
    weaknesses = db.Column(db.Text, default="")
    suggestions = db.Column(db.Text, default="")
    next_steps = db.Column(db.String(500), nullable=True)
    rounds_progress = db.Column(db.Text, nullable=True)  # JSON array string, statuses per round: pending/passed/failed
    status = db.Column(db.String(20), default="Pending", nullable=False)  # Pending, Under Review, Accepted, Rejected
    applied_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    email_sent = db.Column(db.Boolean, default=False)

# ==================== AUTHENTICATION ROUTES ====================

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            data = request.get_json() if request.is_json else request.form
            email = data.get("email", "").strip()
            password = data.get("password", "").strip()
            full_name = data.get("full_name", "").strip()
            role = data.get("role", "user").lower()

            if not email or not password or not full_name:
                return jsonify({"error": "All fields required"}), 400

            if role not in ["user", "hr"]:
                return jsonify({"error": "Invalid role"}), 400

            if User.query.filter_by(email=email).first():
                return jsonify({"error": "Email already registered"}), 400

            user = User(email=email, full_name=full_name, role=role)
            user.set_password(password)
            user.email_confirmed = True  # Auto-confirm for convenience during testing
            db.session.add(user)
            db.session.commit()

            # Optional confirmation email (could be disabled if auto-confirming)
            try:
                token = generate_confirmation_token(user.email)
                confirm_url = url_for("confirm_email", token=token, _external=True)
                subject = "Account Created - ResumeAnalyser"
                body = f"Hi {user.full_name},\n\nYour account has been created on ResumeAnalyser. You can log in now.\n\nThanks,\nResumeAnalyser Team"
                send_email(user.email, subject, body)
            except Exception as e:
                print(f"Skipping email send: {e}")

            return jsonify({"success": True, "message": "Registration successful. You can log in now."}), 200
        except Exception as e:
            # Return JSON error to avoid HTML debug page being sent to fetch client
            print(f"Registration error: {e}")
            return jsonify({"error": "Server error during registration", "details": str(e)}), 500

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            data = request.get_json() if request.is_json else request.form
            email = data.get("email", "").strip()
            password = data.get("password", "").strip()

            if not email or not password:
                return jsonify({"error": "Email and password required"}), 400

            user = User.query.filter_by(email=email).first()
            if not user or not user.check_password(password):
                return jsonify({"error": "Invalid credentials"}), 401

            if not user.email_confirmed:
                return jsonify({"error": "Email not confirmed. Please check your inbox for a confirmation link."}), 403

            session["user_id"] = user.id
            session["role"] = user.role

            redirect_url = "/dashboard" if user.role == "hr" else "/jobs"
            return jsonify({"success": True, "redirect": redirect_url}), 200
        except Exception as e:
            print(f"Login error: {e}")
            return jsonify({"error": "Server error during login", "details": str(e)}), 500

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ==================== ROLE-BASED ACCESS CONTROL ====================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


def hr_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session or session.get("role") != "hr":
            return jsonify({"error": "Access denied: only HR can access this"}), 403
        return f(*args, **kwargs)
    return decorated_function


def user_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session or session.get("role") != "user":
            return jsonify({"error": "Access denied: only candidates can access this"}), 403
        return f(*args, **kwargs)
    return decorated_function


# ==================== ATS ANALYSIS MODULE ====================

def extract_text(pdf_path):
    """Extract text from PDF"""
    try:
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text()
        return text
    except Exception as e:
        return f"Error extracting text: {str(e)}"


def calculate_ats_score(resume_text, job_description, requirements):
    """Calculate ATS score using LLM + keyword matching"""
    prompt = f"""
Analyze this resume against the job requirements and calculate a detailed ATS score.

JOB DESCRIPTION:
{job_description}

REQUIREMENTS:
{requirements}

RESUME:
{resume_text}

Provide EXACTLY this format, NO markdown bolding, NO conversational filler:
ATS_SCORE: [0-100]
SKILL_MATCH: [0-100]
MATCHED_SKILLS: [skill1, skill2, ...]
MISSING_KEYWORDS: [skill1, skill2, ...]
STRENGTHS: [Strength 1 | Strength 2 | Strength 3]
WEAKNESSES: [Weakness 1 | Weakness 2 | Weakness 3]
SUGGESTIONS: [Suggestion 1 | Suggestion 2 | Suggestion 3]
"""

    try:
        if client is None:
            raise ValueError("GROQ_API_KEY is not set")
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error: {str(e)}"


def parse_ats_response(response_text):
    """Parse LLM response into structured data with robust error handling"""
    result = {
        "ats_score": 0,
        "skill_match": 0,
        "matched_skills": "Analyzing...",
        "missing_keywords": "Analyzing...",
        "strengths": "Analyzing...",
        "weaknesses": "Analyzing...",
        "suggestions": "Applying more details soon..."
    }

    # Clean the response text from potential markdown bolding or extra whitespace
    clean_text = response_text.replace("**", "").strip()
    lines = clean_text.split("\n")
    
    for line in lines:
        upper_line = line.upper().strip()
        
        if "ATS_SCORE:" in upper_line:
            match = re.search(r"\d+", line)
            if match: result["ats_score"] = int(match.group())
        elif "SKILL_MATCH:" in upper_line:
            match = re.search(r"\d+", line)
            if match: result["skill_match"] = int(match.group())
        elif "MATCHED_SKILLS:" in upper_line:
            parts = line.split(":", 1)
            if len(parts) > 1: result["matched_skills"] = parts[1].strip() or "None identified"
        elif "MISSING_KEYWORDS:" in upper_line:
            parts = line.split(":", 1)
            if len(parts) > 1: result["missing_keywords"] = parts[1].strip() or "None found"
        elif "STRENGTHS:" in upper_line:
            parts = line.split(":", 1)
            if len(parts) > 1: result["strengths"] = parts[1].strip() or "N/A"
        elif "WEAKNESSES:" in upper_line:
            parts = line.split(":", 1)
            if len(parts) > 1: result["weaknesses"] = parts[1].strip() or "N/A"
        elif "SUGGESTIONS:" in upper_line:
            parts = line.split(":", 1)
            if len(parts) > 1: result["suggestions"] = parts[1].strip() or "N/A"

    return result


# ==================== EMAIL SERVICE ====================

def send_email(to_email, subject, body):
    """Send email notification with fresh configuration"""
    # Fetch fresh configuration to handle runtime .env updates
    email_user = os.getenv("SMTP_EMAIL", "your_email@gmail.com")
    email_pass = os.getenv("SMTP_PASSWORD", "your_password")
    email_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    email_port = int(os.getenv("SMTP_PORT", 587))

    try:
        msg = MIMEMultipart()
        msg["From"] = email_user
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        server = smtplib.SMTP(email_server, email_port)
        server.starttls()
        server.login(email_user, email_pass)
        server.send_message(msg)
        server.quit()
        print(f"Email successfully sent to {to_email}")
        return True
    except Exception as e:
        print(f"!!! EMAIL DELIVERY FAILED to {to_email}: {str(e)}")
        # Check for specific authentication error 535
        if "535" in str(e):
            print("ERROR: Gmail SMTP authentication failed. Suggestion: Verify your 'SMTP_PASSWORD' (must be a 16-character App Password) and ensure 2FA is enabled.")
        return False


def generate_confirmation_token(email):
    serializer = URLSafeTimedSerializer(app.config["SECRET_KEY"])
    return serializer.dumps(email, salt="email-confirm-salt")


def confirm_token(token, expiration=3600 * 24):
    serializer = URLSafeTimedSerializer(app.config["SECRET_KEY"])
    try:
        email = serializer.loads(token, salt="email-confirm-salt", max_age=expiration)
    except (SignatureExpired, BadSignature):
        return None
    return email


@app.route("/confirm/<token>")
def confirm_email(token):
    email = confirm_token(token)
    if not email:
        flash("The confirmation link is invalid or has expired.", "danger")
        return redirect(url_for("login"))

    user = User.query.filter_by(email=email).first()
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("register"))

    if user.email_confirmed:
        flash("Account already confirmed. Please login.", "success")
        return redirect(url_for("login"))

    user.email_confirmed = True
    db.session.commit()
    flash("You have confirmed your account. Thanks!", "success")
    session["user_id"] = user.id
    session["role"] = user.role
    redirect_url = "/dashboard" if user.role == "hr" else "/jobs"
    return redirect(redirect_url)


def send_selection_email(candidate_email, candidate_name, job_title, whatsapp_link=None, social_links=None):
    """Send selection email to candidate"""
    subject = "Job Application Selected - ResumeAnalyser"
    
    body = f"Dear {candidate_name},\n\n"
    body += f"Congratulations! Your resume has been shortlisted for the job role: {job_title}.\n\n"
    
    if whatsapp_link:
        body += f"To stay updated, please join our official WhatsApp group: {whatsapp_link}\n\n"
    
    if social_links:
        body += f"Follow us on social media for updates:\n{social_links}\n\n"
    
    body += "Our HR team will contact you soon for the next process.\n\n"
    body += "Best regards,\nHuman Resources Team"
    
    return send_email(candidate_email, subject, body)


# ==================== HR ROUTES ====================

@app.route("/dashboard")
@login_required
@hr_required
def hr_dashboard():
    """HR Dashboard - view all jobs and applicants. Shows all job posts with optional filters."""
    user_id = session["user_id"]

    # Filters from query string
    title_filter = request.args.get("title", "").strip()
    location_filter = request.args.get("location", "").strip()
    company_filter = request.args.get("company", "").strip()
    owner_filter = request.args.get("owner", "all").strip().lower()  # all | mine | others

    query = JobPost.query
    if title_filter:
        query = query.filter(JobPost.title.ilike(f"%{title_filter}%"))
    if location_filter:
        query = query.filter(JobPost.location.ilike(f"%{location_filter}%"))
    if company_filter:
        query = query.filter(JobPost.company.ilike(f"%{company_filter}%"))

    # Owner filtering
    if owner_filter == "mine":
        query = query.filter(JobPost.hr_id == user_id)
    elif owner_filter == "others":
        query = query.filter(JobPost.hr_id != user_id)

    jobs = query.all()

    dashboard_data = []
    for job in jobs:
        applicants = Application.query.filter_by(job_id=job.id).all()
        top_candidate = None
        if job.hr_id == user_id and applicants:
            top_candidate = max(applicants, key=lambda x: x.ats_score)

        dashboard_data.append({
            "job": job,
            "applicants": applicants,
            "applicant_count": len(applicants),
            "top_candidate": top_candidate,
            "is_owner": job.hr_id == user_id
        })

    return render_template(
        "hr_dashboard.html",
        dashboard_data=dashboard_data,
        title_filter=title_filter,
        location_filter=location_filter,
        company_filter=company_filter,
        owner_filter=owner_filter,
    )


@app.route("/create_job", methods=["POST"])
@login_required
@hr_required
def create_job():
    """HR creates a job post"""
    data = request.get_json() if request.is_json else request.form
    title = data.get("title", "").strip()
    description = data.get("description", "").strip()
    requirements = data.get("requirements", "").strip()
    location = data.get("location", "").strip()
    company = data.get("company", "").strip()
    whatsapp_link = data.get("whatsapp_link", "").strip()
    social_links = data.get("social_links", "").strip()
    # rounds may come as comma-separated string or array; store as pipe-separated string
    rounds_input = data.get("rounds")
    default_rounds = "Resume Shortlist|Online Assessment|Technical Interview|Final Interview"
    if isinstance(rounds_input, list):
        rounds = "|".join([r.strip() for r in rounds_input if r.strip()]) or default_rounds
    elif isinstance(rounds_input, str):
        rounds = "|".join([r.strip() for r in rounds_input.split(",") if r.strip()]) if rounds_input.strip() else default_rounds
    else:
        rounds = default_rounds

    if not title or not description or not requirements:
        return jsonify({"error": "Title, description and requirements are required"}), 400

    job = JobPost(
        title=title,
        description=description,
        requirements=requirements,
        location=location or None,
        company=company or None,
        rounds=rounds,
        whatsapp_link=whatsapp_link or None,
        social_links=social_links or None,
        hr_id=session["user_id"]
    )
    db.session.add(job)
    db.session.commit()

    return jsonify({"success": True, "job_id": job.id, "message": "Job created successfully"}), 201


@app.route("/manage_applicant/<int:app_id>", methods=["POST"])
@login_required
@hr_required
def manage_applicant(app_id):
    """HR accepts or rejects an applicant"""
    data = request.get_json() if request.is_json else request.form
    action = data.get("action", "").lower()  # 'accept' or 'reject'

    if action not in ["accept", "reject"]:
        return jsonify({"error": "Invalid action"}), 400
 
    application = db.session.get(Application, app_id)
    if not application:
        return jsonify({"error": "Application not found"}), 404

    # Verify HR owns this job
    job = application.job
    if job.hr_id != session["user_id"]:
        return jsonify({"error": "Access denied: HR can only manage applications for their own jobs"}), 403

    if action == "accept":
        application.status = "Accepted"
        # Allow HR to provide an optional next-steps link when accepting
        next_steps = data.get("next_steps")
        if next_steps:
            application.next_steps = next_steps

        candidate = db.session.get(User, application.user_id)
        print(f"Attempting to send selection email to {candidate.email}...")
        email_sent = send_selection_email(
            candidate.email, 
            candidate.full_name, 
            job.title, 
            whatsapp_link=job.whatsapp_link,
            social_links=job.social_links
        )
        application.email_sent = email_sent
        if not email_sent:
            print(f"WARNING: Selection email failed for app_id {app_id}. Status marked, but email was not delivered.")
    else:
        application.status = "Rejected"

    db.session.commit()

    return jsonify({
        "success": True,
        "status": application.status,
        "email_sent": application.email_sent,
        "message": f"Applicant {action}ed successfully"
    }), 200


@app.route("/applicants/<int:job_id>")
@login_required
@hr_required
def view_applicants(job_id):
    """View applicants for a specific job"""
    job = db.session.get(JobPost, job_id)
 
    if not job:
        return jsonify({"error": "Job not found"}), 404

    # HR can view applicants for any job; ownership determines actions (accept/reject/download)
    is_owner = job.hr_id == session.get("user_id")

    applicants = Application.query.filter_by(job_id=job_id).all()

    applicant_list = []
    for app in applicants:
        candidate = db.session.get(User, app.user_id)
        # Parse rounds_progress JSON if present
        rp = []
        if app.rounds_progress:
            try:
                rp = json.loads(app.rounds_progress)
            except Exception:
                rp = []

        applicant_list.append({
            "id": app.id,
            "name": candidate.full_name,
            "email": candidate.email,
            "ats_score": app.ats_score,
            "resume_link": f"/download/{app.id}" if is_owner else None,
            "status": app.status,
            "applied_at": app.applied_at.strftime("%Y-%m-%d %H:%M"),
            "rounds_progress": rp
        })

    return jsonify({
        "job_title": job.title,
        "applicants": applicant_list,
        "total_applicants": len(applicants),
        "is_owner": is_owner,
        "rounds": job.rounds.split('|') if job and job.rounds else []
    }), 200


@app.route("/update_round/<int:app_id>", methods=["POST"])
@login_required
@hr_required
def update_round(app_id):
    """Update a candidate's status for a specific round (HR only, owner-only)."""
    data = request.get_json() if request.is_json else request.form
    round_index = data.get("round_index")
    status = data.get("status")  # expected: 'pending'|'passed'|'failed'

    if round_index is None or status is None:
        return jsonify({"error": "round_index and status are required"}), 400

    try:
        round_index = int(round_index)
    except Exception:
        return jsonify({"error": "round_index must be an integer"}), 400
 
    application = db.session.get(Application, app_id)
    if not application:
        return jsonify({"error": "Application not found"}), 404
 
    job = db.session.get(JobPost, application.job_id)
    if job.hr_id != session.get("user_id"):
        return jsonify({"error": "Access denied"}), 403

    rounds = job.rounds.split('|') if job and job.rounds else []
    if round_index < 0 or round_index >= len(rounds):
        return jsonify({"error": "round_index out of range"}), 400

    # Load existing progress or initialize
    rp = []
    if application.rounds_progress:
        try:
            rp = json.loads(application.rounds_progress)
        except Exception:
            rp = []
    if not rp:
        rp = ["pending"] * len(rounds)

    rp[round_index] = status
    application.rounds_progress = json.dumps(rp)

    # If last round passed -> accept; if any failed -> reject
    if status == "passed" and round_index == len(rounds) - 1:
        application.status = "Accepted"
    if status == "failed":
        application.status = "Rejected"

    db.session.commit()
    return jsonify({"success": True, "rounds_progress": rp, "status": application.status}), 200


@app.route("/delete_job/<int:job_id>", methods=["POST"])
@login_required
@hr_required
def delete_job(job_id):
    """Allow HR to delete a job post they created"""
    job = db.session.get(JobPost, job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404

    if job.hr_id != session.get("user_id"):
        return jsonify({"error": "Access denied: cannot delete this job"}), 403

    db.session.delete(job)
    db.session.commit()

    return jsonify({"success": True, "message": "Job deleted successfully"}), 200


# ==================== USER (CANDIDATE) ROUTES ====================

@app.route("/jobs")
@login_required
@user_required
def view_jobs():
    """View available job posts with optional filters"""
    title_filter = request.args.get("title", "").strip()
    location_filter = request.args.get("location", "").strip()
    company_filter = request.args.get("company", "").strip()

    query = JobPost.query
    if title_filter:
        query = query.filter(JobPost.title.ilike(f"%{title_filter}%"))
    if location_filter:
        query = query.filter(JobPost.location.ilike(f"%{location_filter}%"))
    if company_filter:
        query = query.filter(JobPost.company.ilike(f"%{company_filter}%"))

    jobs = query.all()
    
    user_id = session["user_id"]
    applied_job_ids = [app.job_id for app in Application.query.filter_by(user_id=user_id).all()]
    
    jobs_list = []
    for job in jobs:
        jobs_list.append({
            "id": job.id,
            "title": job.title,
            "description": job.description,
            "requirements": job.requirements,
            "location": job.location,
            "company": job.company,
            "created_at": job.created_at.strftime("%Y-%m-%d"),
            "applicants": job.get_applicant_count(),
            "already_applied": job.id in applied_job_ids
        })
    
    return render_template("user_jobs.html", jobs=jobs_list)


@app.route("/apply_job/<int:job_id>", methods=["POST"])
@login_required
@user_required
def apply_job(job_id):
    """User applies to a job with resume"""
    job = db.session.get(JobPost, job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404

    user_id = session["user_id"]
    
    # Check if already applied
    existing_app = Application.query.filter_by(user_id=user_id, job_id=job_id).first()
    if existing_app:
        return jsonify({"error": "You have already applied to this job"}), 400

    if "resume" not in request.files:
        return jsonify({"error": "Resume file required"}), 400

    file = request.files["resume"]
    if not file.filename.endswith(".pdf"):
        return jsonify({"error": "Only PDF files allowed"}), 400

    # Save resume
    filename = f"{user_id}_{job_id}_{datetime.now(timezone.utc).timestamp()}.pdf"
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)

    # Extract text and analyze
    resume_text = extract_text(filepath)
    ats_response = calculate_ats_score(resume_text, job.description, job.requirements)
    ats_data = parse_ats_response(ats_response)

    # Create application
    application = Application(
        user_id=user_id,
        job_id=job_id,
        resume_path=filepath,
        ats_score=ats_data["ats_score"],
        skill_match=ats_data["skill_match"],
        matched_skills=ats_data["matched_skills"],
        missing_keywords=ats_data["missing_keywords"],
        strengths=ats_data["strengths"],
        weaknesses=ats_data["weaknesses"],
        suggestions=ats_data["suggestions"],
        status="Under Review"
    )
    db.session.add(application)
    db.session.commit()

    return jsonify({
        "success": True,
        "application_id": application.id,
        "ats_score": ats_data["ats_score"],
        "skill_match": ats_data["skill_match"]
    }), 201


@app.route("/my_applications")
@login_required
@user_required
def my_applications():
    """View user's applications and status"""
    user_id = session["user_id"]
    applications = Application.query.filter_by(user_id=user_id).all()

    applications_list = []
    for app in applications:
        job = db.session.get(JobPost, app.job_id)
        rounds = job.rounds.split('|') if job and job.rounds else []
        rp = []
        if app.rounds_progress:
            try:
                rp = json.loads(app.rounds_progress)
            except Exception:
                rp = []

        applications_list.append({
            "id": app.id,
            "job_title": job.title,
            "status": app.status,
            "ats_score": app.ats_score,
            "applied_at": app.applied_at.strftime("%Y-%m-%d %H:%M"),
            "skill_match": app.skill_match,
            "next_steps": app.next_steps,
            "rounds": rounds,
            "rounds_progress": rp
        })

    return render_template("user_applications.html", applications=applications_list)


@app.route("/resume_analysis/<int:app_id>")
@login_required
@user_required
def resume_analysis(app_id):
    """View detailed resume analysis"""
    application = db.session.get(Application, app_id)
    if not application:
        return jsonify({"error": "Application not found"}), 404

    if application.user_id != session["user_id"]:
        return jsonify({"error": "Access denied"}), 403

    # include rounds info and rounds_progress for UI
    job = db.session.get(JobPost, application.job_id)
    rounds = job.rounds.split('|') if job and job.rounds else []

    rp = []
    if application.rounds_progress:
        try:
            rp = json.loads(application.rounds_progress)
        except Exception:
            rp = []

    analysis = {
        "ats_score": f"{application.ats_score}/100",
        "skill_match": f"{application.skill_match}%",
        "matched_skills": application.matched_skills,
        "missing_keywords": application.missing_keywords,
        "strengths": application.strengths,
        "weaknesses": application.weaknesses,
        "suggestions": application.suggestions,
        "status": application.status
    }

    analysis["rounds"] = rounds
    analysis["rounds_progress"] = rp

    return jsonify(analysis), 200


@app.route("/download/<int:app_id>")
@login_required
def download_resume(app_id):
    """Download resume for HR"""
    application = db.session.get(Application, app_id)
    if not application:
        return jsonify({"error": "Application not found"}), 404

    # Check permissions
    job = application.job
    if session.get("role") == "hr" and job.hr_id != session["user_id"]:
        return jsonify({"error": "Access denied"}), 403

    if session.get("role") == "user" and application.user_id != session["user_id"]:
        return jsonify({"error": "Access denied"}), 403

    from flask import send_file
    return send_file(application.resume_path, as_attachment=True)


# ==================== GENERAL ROUTES ====================

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("hr_dashboard" if session.get("role") == "hr" else "view_jobs"))
    return redirect(url_for("login"))


@app.route("/favicon.ico")
def favicon():
    return "", 204


# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Page not found"}), 404


@app.errorhandler(500)
def server_error(error):
    return jsonify({"error": "Server error"}), 500


# ==================== DATABASE INITIALIZATION ====================

with app.app_context():
    # Ensure DB schema includes new columns added to models (backfill simple migrations)
    def ensure_db_schema():
        # Check whether the 'email_confirmed' column exists in the user table; if not, add it.
        try:
            # User table
            res = db.session.execute(text('PRAGMA table_info("user")')).fetchall()
            cols = [r[1] for r in res]
            if 'email_confirmed' not in cols:
                db.session.execute(text('ALTER TABLE "user" ADD COLUMN email_confirmed BOOLEAN DEFAULT 0'))
                db.session.commit()
                print("Added missing column 'email_confirmed' to user table.")
            
            # JobPost table
            res = db.session.execute(text('PRAGMA table_info("job_post")')).fetchall()
            cols = [r[1] for r in res]
            if 'whatsapp_link' not in cols:
                db.session.execute(text('ALTER TABLE "job_post" ADD COLUMN whatsapp_link VARCHAR(500)'))
            if 'social_links' not in cols:
                db.session.execute(text('ALTER TABLE "job_post" ADD COLUMN social_links TEXT'))
            db.session.commit()
            
            # Backfill: confirm all current users
            db.session.execute(text('UPDATE "user" SET email_confirmed = 1 WHERE email_confirmed = 0'))
            db.session.commit()
        except Exception as e:
            print(f"Schema-check error: {e}")

    ensure_db_schema()
    db.create_all()


# ==================== RUN SERVER ====================

if __name__ == "__main__":
    app.run(debug=True, port=5000)
