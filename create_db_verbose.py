#!/usr/bin/env python3
import traceback
import os
os.chdir(r'C:\Finalproject\resumeAnalyser')

try:
    print("📂 Current directory:", os.getcwd())
    print("📦 Importing Flask app...")
    from main import app, db
    
    print("🔧 Creating database context...")
    with app.app_context():
        print("🗄️  Running db.create_all()...")
        db.create_all()
        print("✅ All tables created successfully!")
        
        # Verify tables exist
        from sqlalchemy import inspect
        inspector = inspect(db.engine)
        tables = inspector.get_table_names()
        print(f"\n📋 Tables created:")
        for table in tables:
            print(f"   ✓ {table}")
            
except Exception as e:
    print(f"❌ Error occurred: {e}")
    traceback.print_exc()
