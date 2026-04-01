import sys
sys.path.insert(0, '.')
from main import app, db

try:
    with app.app_context():
        db.create_all()
        print("✅ Database created successfully with all tables!")
        print("   - user")
        print("   - job_post (with location and company fields)")
        print("   - application")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
