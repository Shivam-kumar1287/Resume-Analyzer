# 📄 Resume Analyzer & Job Application System

A comprehensive Flask-based system for managing job applications with AI-powered ATS (Applicant Tracking System) resume analysis, role-based access control, and automated email notifications.

## ✨ Features

### For HR (Human Resources)
- ✅ Create and manage job postings
- ✅ View all applicants with ATS scores
- ✅ Accept/Reject candidates with automated emails
- ✅ Track applicant status (Pending, Under Review, Accepted, Rejected)
- ✅ View top candidates by ATS score
- ✅ Download applicant resumes

### For Candidates (Users)
- ✅ Register and login
- ✅ Browse available job postings
- ✅ Upload resume and apply to jobs
- ✅ Receive AI-powered resume analysis
- ✅ Track application status
- ✅ View detailed feedback on resume

### AI-Powered ATS Scoring
- **ATS Score**: 0-100 based on job match
- **Skill Match %**: Percentage of required skills found
- **Matched Skills**: List of relevant skills from resume
- **Missing Keywords**: Important skills/keywords not in resume
- **Strengths**: Key resume strengths
- **Weaknesses**: Areas for improvement
- **Suggestions**: Actionable improvement recommendations

## 🚀 Getting Started

### Prerequisites
- Python 3.8+
- pip (Python package manager)
- Gmail account (for email notifications)
- Groq API key (for LLM-powered resume analysis)

### Installation

1. **Clone/Extract the project**
```bash
cd c:\Finalproject\resumeAnalyser
```

2. **Create a virtual environment**
```bash
python -m venv venv
venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**
```bash
# Copy the example file
copy .env.example .env

# Edit .env with your credentials:
# - GROQ_API_KEY: Get from https://console.groq.com
# - SMTP_EMAIL: Your Gmail address
# - SMTP_PASSWORD: Gmail App Password (not regular password)
```

### Obtaining API Keys & Passwords

#### Groq API Key
1. Visit https://console.groq.com
2. Sign up/Login
3. Create an API key
4. Copy it to your `.env` file

#### Gmail App Password
1. Enable 2-Step Verification on your Google Account
2. Go to https://myaccount.google.com/apppasswords
3. Select "Mail" and "Windows Computer"
4. Google generates an app password
5. Copy it to your `.env` file as `SMTP_PASSWORD`

### Running the Application

```bash
# Activate virtual environment (if not already activated)
venv\Scripts\activate

# Run the Flask app
python main.py
```

The application will start at: **http://localhost:5000**

## 📊 Usage Guide

### For HR Users

#### 1. Register as HR
- Click "Register"
- Select "HR" role
- Fill in details and create account

#### 2. Create Job Posts
- Go to HR Dashboard
- Fill in Job Title, Description, and Requirements
- Click "Create Job Post"

#### 3. Manage Applicants
- Click "View Applicants" on a job
- See all candidates with their ATS scores
- Click "Resume" to download and view
- Click "Accept" or "Reject" to manage applications
  - Accepting sends an automated selection email
  - Rejection updates the status

### For Candidates

#### 1. Register as Candidate
- Click "Register"
- Select "Candidate" role
- Fill in details and create account

#### 2. Browse Jobs
- Go to "Available Jobs"
- Read job descriptions and requirements
- Click "Apply Now" to submit application

#### 3. Upload Resume
- Click "Apply Now" on a job
- Upload your PDF resume
- System analyzes resume automatically

#### 4. View Analysis
- Go to "My Applications"
- Click "View Detailed Analysis" to see:
  - ATS Score
  - Skill Match Percentage
  - Matched Skills
  - Missing Keywords
  - Strengths & Weaknesses
  - Improvement Suggestions

#### 5. Track Status
- **Applied**: Initially submitted
- **Under Review**: HR is reviewing
- **Accepted**: Congratulations! Check email
- **Rejected**: Application not selected

## 🗄️ Database Schema

### User Model
- Email (unique)
- Full Name
- Password (hashed)
- Role (hr/user)
- Created At

### JobPost Model
- Title
- Description
- Requirements
- HR Creator ID
- Created At

### Application Model
- User ID (Candidate)
- Job ID
- Resume Path
- ATS Score & Skill Match %
- Matched Skills, Missing Keywords
- Strengths, Weaknesses, Suggestions
- Status (Pending/Under Review/Accepted/Rejected)
- Email Sent (Boolean)

## 📧 Email Notifications

When HR accepts a candidate, they receive:

**Subject:** Job Application Selected

**Body:**
```
Dear [Candidate Name],

Congratulations! Your resume has been shortlisted for the job role: [Job Title].

Our HR team will contact you soon for the next process.

Best regards,
Human Resources Team
```

## 🔒 Security Features

- ✅ Password hashing with werkzeug
- ✅ Session-based authentication
- ✅ Role-based access control (RBAC)
- ✅ HR can only manage their own job postings
- ✅ Candidates can only view their applications
- ✅ Secure file storage for resumes

## 📁 Project Structure

```
resumeAnalyser/
├── main.py                          # Main Flask application
├── requirements.txt                 # Python dependencies
├── .env.example                     # Environment variables template
├── .env                             # (create from .env.example)
├── resume_analyzer.db               # SQLite database (auto-created)
├── uploads/                         # Uploaded resume PDFs
├── templates/
│   ├── login.html                  # Login page
│   ├── register.html               # Registration page
│   ├── hr_dashboard.html           # HR management dashboard
│   ├── user_jobs.html              # Job browsing/application
│   └── user_applications.html      # Application tracking
└── README.md                        # This file
```

## 🛠️ API Endpoints

### Authentication
- `POST /register` - Register new user
- `POST /login` - Login user
- `GET /logout` - Logout user

### HR Routes
- `GET /dashboard` - HR dashboard
- `POST /create_job` - Create job posting
- `POST /manage_applicant/<id>` - Accept/Reject applicant
- `GET /applicants/<job_id>` - View job applicants

### User Routes
- `GET /jobs` - Browse jobs
- `POST /apply_job/<job_id>` - Apply to job
- `GET /my_applications` - View applications
- `GET /resume_analysis/<app_id>` - View resume analysis
- `GET /download/<app_id>` - Download resume

## 🎯 ATS Scoring Methodology

The system uses the Groq LLM with the following logic:

**Positive Factors:**
- Relevant skills found in resume
- Tools/technologies matching job requirements
- Quantified achievements and results
- Clear project experience
- Professional formatting

**Negative Factors:**
- Missing core required skills
- No measurable impact statements
- Vague or unclear experience
- Poor document structure
- Missing keywords

## 🐛 Troubleshooting

### Issue: "Error extracting text"
- Ensure the PDF is readable and not corrupted
- Try converting the PDF to a standard format

### Issue: "Email not sending"
- Check SMTP credentials in .env
- Enable "Less secure app access" if using personal Gmail
- Use Gmail App Password, not regular password

### Issue: "Groq API error"
- Verify GROQ_API_KEY is correct
- Check API key hasn't expired
- Ensure you have API credits

### Issue: Database locked
- Close all running instances of the app
- Delete `resume_analyzer.db` and restart (data will be lost)

## 📝 Sample Workflow

1. **HR Creates Job**
   - Logs in as HR
   - Creates "Senior Software Engineer" position
   - Adds requirements: "Python, Django, PostgreSQL, AWS"

2. **Candidate Applies**
   - Registers as Candidate
   - Browses jobs
   - Finds "Senior Software Engineer"
   - Uploads resume
   - Receives ATS Score: 85/100, Skill Match: 92%

3. **HR Reviews**
   - Sees candidate in applicants list
   - Reviews resume and analysis
   - Clicks "Accept"
   - System sends selection email to candidate

4. **Candidate Updates Status**
   - Checks email
   - Logs in to see "Accepted" status
   - Views detailed analysis for interview prep

## 🚀 Deployment

### Local Network Access
```bash
# Change in main.py
app.run(debug=True, host='0.0.0.0', port=5000)
# Access from: http://<your_ip>:5000
```

### Production Deployment
```bash
# Using Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 main:app
```

## 📄 License

This project is for educational and internal use.

## 📧 Support

For issues or questions, check:
1. The Troubleshooting section above
2. Application logs in console output
3. Database errors in `resume_analyzer.db`

---

**Built with ❤️ using Flask, SQLAlchemy, and Groq LLM**
