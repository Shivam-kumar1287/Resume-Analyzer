# Database Utilities

from main import app, db, User, JobPost, Application
from datetime import datetime

def create_sample_data():
    """Create sample data for testing"""
    with app.app_context():
        # Check if data already exists
        if User.query.first():
            print("Database already has data. Skipping sample creation.")
            return

        # Create sample HR
        hr = User(
            email="hr@company.com",
            full_name="Alice Johnson",
            role="hr"
        )
        hr.set_password("password123")
        db.session.add(hr)
        db.session.commit()

        # Create sample candidate
        candidate = User(
            email="candidate@example.com",
            full_name="Bob Smith",
            role="user"
        )
        candidate.set_password("password123")
        db.session.add(candidate)
        db.session.commit()

        # Create sample job
        job = JobPost(
            title="Senior Python Developer",
            description="We're looking for an experienced Python developer to join our team. You'll work on backend services, API development, and data processing.",
            requirements="Python 3.8+, Django/Flask, PostgreSQL, REST APIs, Git, Linux",
            hr_id=hr.id
        )
        db.session.add(job)
        db.session.commit()

        print("✅ Sample data created successfully!")
        print("\n📝 Test Accounts:")
        print(f"   HR: Email: hr@company.com | Password: password123")
        print(f"   Candidate: Email: candidate@example.com | Password: password123")

def reset_database():
    """Reset entire database"""
    with app.app_context():
        print("⚠️  Deleting all tables...")
        db.drop_all()
        print("✅ All tables deleted")
        print("📝 Tables will be recreated on next app run")

def list_all_users():
    """List all users"""
    with app.app_con text():
        users = User.query.all()
        if not users:
            print("No users found")
            return
        
        print(f"\n📊 Total Users: {len(users)}\n")
        for user in users:
            role_emoji = "👔" if user.role == "hr" else "👨‍💼"
            print(f"{role_emoji} {user.full_name} ({user.email}) - Role: {user.role}")

def list_all_jobs():
    """List all job posts"""
    with app.app_context():
        jobs = JobPost.query.all()
        if not jobs:
            print("No jobs found")
            return
        
        print(f"\n📊 Total Jobs: {len(jobs)}\n")
        for job in jobs:
            hr = User.query.get(job.hr_id)
            applicants = Application.query.filter_by(job_id=job.id).count()
            print(f"💼 {job.title}")
            print(f"   Created by: {hr.full_name}")
            print(f"   Applicants: {applicants}")
            print(f"   Created at: {job.created_at}\n")

def list_applications():
    """List all applications"""
    with app.app_context():
        apps = Application.query.all()
        if not apps:
            print("No applications found")
            return
        
        print(f"\n📊 Total Applications: {len(apps)}\n")
        for app_record in apps:
            candidate = User.query.get(app_record.user_id)
            job = JobPost.query.get(app_record.job_id)
            print(f"📝 {candidate.full_name} → {job.title}")
            print(f"   ATS Score: {app_record.ats_score}/100")
            print(f"   Status: {app_record.status}")
            print(f"   Applied: {app_record.applied_at}\n")

def get_user_applications(email):
    """Get all applications for a user by email"""
    with app.app_context():
        user = User.query.filter_by(email=email).first()
        if not user:
            print(f"User {email} not found")
            return
        
        apps = Application.query.filter_by(user_id=user.id).all()
        if not apps:
            print(f"No applications found for {email}")
            return
        
        print(f"\n📊 Applications for {user.full_name}:\n")
        for app_record in apps:
            job = JobPost.query.get(app_record.job_id)
            print(f"📝 {job.title}")
            print(f"   ATS Score: {app_record.ats_score}/100")
            print(f"   Skill Match: {app_record.skill_match}%")
            print(f"   Status: {app_record.status}\n")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Database Utilities\n")
        print("Usage: python db_utils.py [command]\n")
        print("Commands:")
        print("  sample      - Create sample test data")
        print("  reset       - Reset database (DELETE ALL DATA)")
        print("  users       - List all users")
        print("  jobs        - List all jobs")
        print("  apps        - List all applications")
        print("  apps-of [email] - Get applications for specific user")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "sample":
        create_sample_data()
    elif command == "reset":
        confirm = input("⚠️  This will delete ALL data. Type 'YES' to confirm: ")
        if confirm == "YES":
            reset_database()
        else:
            print("Cancelled")
    elif command == "users":
        list_all_users()
    elif command == "jobs":
        list_all_jobs()
    elif command == "apps":
        list_applications()
    elif command == "apps-of" and len(sys.argv) > 2:
        get_user_applications(sys.argv[2])
    else:
        print(f"Unknown command: {command}")
