# 🚀 QUICK START GUIDE

## ⚡ Setup (5 Minutes)

### Step 1: Install Dependencies
```bash
cd c:\Finalproject\resumeAnalyser
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### Step 2: Configure Environment
```bash
# Copy template
copy .env.example .env

# Edit .env with:
# 1. Your GROQ_API_KEY from https://console.groq.com
# 2. Your Gmail + App Password
```

### Step 3: Run Application
```bash
python main.py
```

### Step 4: Access
Open browser: **http://localhost:5000**

---

## 👥 Test Accounts

### Create Test HR Account
1. Click "Register"
2. Select "HR"
3. Fill: Name, Email, Password
4. Click "Create Account"
5. You're in HR Dashboard!

### Create Test Candidate Account
1. Click "Register"  
2. Select "Candidate"
3. Fill: Name, Email, Password
4. Click "Create Account"
5. You're in Jobs list!

---

## 🎯 Test Workflow

### As HR:
1. ✅ Create a job post
   - Title: "Python Developer"
   - Description: "Build amazing applications"
   - Requirements: "Python, Flask, REST APIs"
2. ✅ View dashboard

### As Candidate:
1. ✅ View available jobs
2. ✅ Apply with PDF resume
3. ✅ See ATS score immediately
4. ✅ Check "My Applications"
5. ✅ See detailed resume analysis

### As HR Again:
1. ✅ Check "View Applicants"
2. ✅ Download resume
3. ✅ Click "Accept"
4. ✅ System sends email (check logs)

---

## 📧 Email Setup Issues?

**If emails show in console but don't arrive:**

1. Check your Gmail allows "Less Secure Apps"
   - Go to https://myaccount.google.com/lesssecureapps
   - Enable if needed

2. Make sure using **App Password**, not regular password
   - Generate here: https://myaccount.google.com/apppasswords
   - Select "Mail" + "Windows Computer"

3. Double-check SMTP settings in .env:
   ```
   SMTP_EMAIL=your_gmail@gmail.com
   SMTP_PASSWORD=xxxx xxxx xxxx xxxx  (app password)
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   ```

---

## 🔧 Common Commands

### Reset Database
```bash
# Delete database (WARNING: Erases all data!)
rm resume_analyzer.db
# Restart app - fresh database created
python main.py
```

### Run with Different Port
```bash
# Edit line: app.run(debug=True, port=5000)
# Change 5000 to your port (e.g., 8000)
python main.py
```

### Access from Another Computer
```bash
# Edit main.py:
app.run(debug=True, host='0.0.0.0', port=5000)

# Then access: http://<YOUR_IP>:5000
```

---

## 📊 Key Features Checklist

- [x] User Registration (HR & Candidate roles)
- [x] Secure Login/Authentication
- [x] HR Create Jobs
- [x] Candidate Apply to Jobs
- [x] AI Resume Analysis (ATS Scoring)
- [x] HR Applicant Dashboard
- [x] Accept/Reject Functionality
- [x] Email Notifications
- [x] Resume Download
- [x] Application Status Tracking
- [x] Detailed Resume Analysis View
- [x] Role-Based Access Control

---

## 📞 Troubleshooting

| Issue | Solution |
|-------|----------|
| "404 Not Found" | Make sure app.run() has debug=True and app is running |
| "Email not sending" | Check SMTP credentials and App Password in .env |
| "Can't upload resume" | Ensure file is PDF, not DOCX or images |
| "Strange ATS score" | Groq API takes time - results improve with more detailed resume |
| "Can't login" | Check email/password, try register with new account |
| Database Error | Delete resume_analyzer.db, restart app |

---

## 🎓 Next Steps

1. ✅ Test complete workflow
2. ✅ Customize job descriptions
3. ✅ Try different resume formats
4. ✅ Add your HR email for testing
5. ✅ Deploy to production (see README.md)

---

**Happy recruiting! 🎉**
