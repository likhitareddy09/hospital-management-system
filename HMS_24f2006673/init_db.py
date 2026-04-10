from flask import Flask
from models import db, User, Admin, Department, Doctor, Patient, Appointment, Treatment
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta

def create_app():
    """Create and configure Flask app"""
    app = Flask(__name__)
    
    # Database configuration
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hospital.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
    
    db.init_app(app)
    
    return app


def init_database():
    """Initialize database with tables and default data"""
    app = create_app()
    
    with app.app_context():
        print("🏥 Creating database tables...")
        
        # Drop all tables (for fresh start - remove in production)
        db.drop_all()
        
        # Create all tables
        db.create_all()
        print("✅ Database tables created successfully!")
        
        # Create default admin
        create_admin()
        
        # Create sample departments
        create_departments()
        
        print("\n🎉 Database initialization completed!")
        print("\n📋 Default Login Credentials:")
        print("   Username: admin")
        print("   Password: admin123")
        print("   Role: Admin\n")


def create_admin():
    """Create default admin user programmatically"""
    print("\n👤 Creating default admin...")
    
    # Check if admin already exists
    existing_admin = User.query.filter_by(username='admin').first()
    if existing_admin:
        print("⚠️  Admin already exists, skipping...")
        return
    
    # Create admin user
    admin_user = User(
        username='admin',
        email='admin@hospital.com',
        password=generate_password_hash('admin123'),
        role='admin'
    )
    db.session.add(admin_user)
    db.session.flush()  # Get the user ID
    
    # Create admin profile
    admin_profile = Admin(
        user_id=admin_user.id,
        name='Hospital Administrator',
        contact='+91-1234567890'
    )
    db.session.add(admin_profile)
    db.session.commit()
    
    print("✅ Admin created successfully!")


def create_departments():
    """Create sample departments/specializations"""
    print("\n🏥 Creating sample departments...")
    
    # Check if departments already exist
    if Department.query.count() > 0:
        print("⚠️  Departments already exist, skipping...")
        return
    
    departments = [
        {
            'name': 'Cardiology',
            'description': 'Heart and cardiovascular system specialists'
        },
        {
            'name': 'Neurology',
            'description': 'Brain and nervous system specialists'
        },
        {
            'name': 'Orthopedics',
            'description': 'Bone, joint, and muscle specialists'
        },
        {
            'name': 'Pediatrics',
            'description': 'Child healthcare specialists'
        },
        {
            'name': 'Dermatology',
            'description': 'Skin, hair, and nail specialists'
        },
        {
            'name': 'General Medicine',
            'description': 'General health and common ailments'
        },
        {
            'name': 'ENT',
            'description': 'Ear, Nose, and Throat specialists'
        },
        {
            'name': 'Ophthalmology',
            'description': 'Eye care specialists'
        }
    ]
    
    for dept_data in departments:
        dept = Department(**dept_data)
        db.session.add(dept)
    
    db.session.commit()
    print(f"✅ {len(departments)} departments created successfully!")


def create_sample_data():
    """Optional: Create sample doctors and patients for testing"""
    app = create_app()
    
    with app.app_context():
        print("\n📝 Creating sample data for testing...")
        
        # Create sample doctor
        cardiology = Department.query.filter_by(name='Cardiology').first()
        
        # Doctor user
        doctor_user = User(
            username='dr_sharma',
            email='sharma@hospital.com',
            password=generate_password_hash('doctor123'),
            role='doctor'
        )
        db.session.add(doctor_user)
        db.session.flush()
        
        # Doctor profile
        doctor = Doctor(
            user_id=doctor_user.id,
            name='Dr. Rajesh Sharma',
            specialization_id=cardiology.id,
            contact='+91-9876543210',
            qualification='MBBS, MD Cardiology',
            experience=10,
            working_hours='9:00 AM - 5:00 PM',
            available_days='Monday,Tuesday,Wednesday,Thursday,Friday',
            rating=4.5
        )
        db.session.add(doctor)
        
        # Patient user
        patient_user = User(
            username='john_doe',
            email='john@example.com',
            password=generate_password_hash('patient123'),
            role='patient'
        )
        db.session.add(patient_user)
        db.session.flush()
        
        # Patient profile
        patient = Patient(
            user_id=patient_user.id,
            name='John Doe',
            age=35,
            gender='Male',
            contact='+91-9999888877',
            address='123 Main Street, Mumbai',
            blood_group='O+'
        )
        db.session.add(patient)
        
        db.session.commit()
        print("✅ Sample doctor and patient created!")
        print("\n   Doctor Login - Username: dr_sharma, Password: doctor123")
        print("   Patient Login - Username: john_doe, Password: patient123\n")


if __name__ == '__main__':
    print("=" * 60)
    print("   HOSPITAL MANAGEMENT SYSTEM - DATABASE INITIALIZATION")
    print("=" * 60)
    
    # Initialize database
    init_database()
    
    # Optional: Create sample data for testing
    create_sample = input("\n❓ Do you want to create sample data for testing? (y/n): ")
    if create_sample.lower() == 'y':
        create_sample_data()
    
    print("\n✨ All done! You can now run your Flask application.")
    print("=" * 60)