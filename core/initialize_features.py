"""
Initialize All Enhanced Features — run once after installing dependencies.
"""
import os
import mysql.connector
from config import DB_CONFIG


def initialize_new_features():
    """Initialize database schema and sample data for new features."""
    print("🚀 Initializing Enhanced Features...")

    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        print("✅ Connected to database")

        schema_file = 'schema_updates.sql'
        if os.path.exists(schema_file):
            print("📄 Reading schema updates...")
            with open(schema_file, 'r', encoding='utf-8') as f:
                sql_script = f.read()
            statements = [s.strip() for s in sql_script.split(';') if s.strip()]
            for i, statement in enumerate(statements, 1):
                try:
                    cursor.execute(statement)
                    print(f"  ✓ Executed statement {i}/{len(statements)}")
                except mysql.connector.Error as e:
                    if any(x in str(e) for x in ('Duplicate', 'already exists', '1060')):
                        print(f"  ⚠ Statement {i} already applied (skipped)")
                    else:
                        print(f"  ✗ Error in statement {i}: {e}")
            conn.commit()
            print("✅ Schema updates applied successfully")
        else:
            print("⚠️  schema_updates.sql not found")

        print("\n📊 Creating sample data...")

        # Demo parent — password loaded from env, never hardcoded
        try:
            import bcrypt
            _parent_user = os.getenv('SEED_PARENT_USER', 'parent_demo')
            _parent_pass = os.getenv('SEED_PARENT_PASS', '')
            if not _parent_pass:
                raise RuntimeError("Set SEED_PARENT_PASS in .env before running this script.")
            _parent_email = os.getenv('SEED_PARENT_EMAIL', 'parent@example.com')
            _parent_phone = os.getenv('SEED_PARENT_PHONE', '')
            hashed = bcrypt.hashpw(_parent_pass.encode(), bcrypt.gensalt()).decode('utf-8')
            cursor.execute(
                "INSERT INTO users (username, password_hash, role, email, phone) "
                "VALUES (%s, %s, 'parent', %s, %s)",
                (_parent_user, hashed, _parent_email, _parent_phone or None)
            )
            parent_id = cursor.lastrowid
            print("  ✓ Created demo parent account")
            cursor.execute(
                "INSERT INTO parent_student_link (parent_id, student_id, relationship) "
                "VALUES (%s, 1, 'father')",
                (parent_id,)
            )
            print("  ✓ Linked parent to student")
        except mysql.connector.Error as e:
            if 'Duplicate' not in str(e):
                print(f"  ⚠ Parent setup: {e}")

        # Sample library books
        try:
            books = [
                ('978-0-13-468599-1', 'Introduction to Algorithms', 'Thomas H. Cormen', 'MIT Press', 5),
                ('978-0-07-338093-0', 'Database System Concepts', 'Abraham Silberschatz', 'McGraw-Hill', 3),
                ('978-0-13-235088-4', 'Clean Code', 'Robert C. Martin', 'Prentice Hall', 4),
            ]
            for isbn, title, author, publisher, qty in books:
                cursor.execute(
                    "INSERT INTO library_books (isbn, title, author, publisher, quantity, available) "
                    "VALUES (%s, %s, %s, %s, %s, %s)",
                    (isbn, title, author, publisher, qty, qty)
                )
            print(f"  ✓ Added {len(books)} sample books to library")
        except mysql.connector.Error as e:
            if 'Duplicate' not in str(e):
                print(f"  ⚠ Library setup: {e}")

        # Sample fee structure
        try:
            cursor.execute(
                "INSERT INTO fee_structure (class_id, amount, term, due_date) VALUES "
                "(1, 5000.00, 'Term 1', '2024-04-30'), (1, 5000.00, 'Term 2', '2024-09-30')"
            )
            print("  ✓ Created sample fee structure")
        except mysql.connector.Error as e:
            if 'Duplicate' not in str(e):
                print(f"  ⚠ Fee structure setup: {e}")

        conn.commit()
        print("\n✅ All features initialized successfully!")
        print("\n📝 Next Steps:")
        print("  1. Configure .env file with cloud credentials")
        print("  2. Run: python mobile_api.py (for mobile app)")
        print("  3. Update main.py with integration code")
        print("  4. Test new features in the application")
        print("\n🔐 Demo parent username:", os.getenv('SEED_PARENT_USER', 'parent_demo'))
        print("   (password set via SEED_PARENT_PASS in .env)")

    except mysql.connector.Error as e:
        print(f"❌ Database error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()
            print("\n🔌 Database connection closed")


if __name__ == "__main__":
    print("=" * 60)
    print("  ENHANCED FEATURES INITIALIZATION")
    print("=" * 60)
    print()
    response = input("This will update your database schema. Continue? (yes/no): ")
    if response.lower() in ('yes', 'y'):
        initialize_new_features()
    else:
        print("❌ Initialization cancelled")
