import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "derma_ai.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # 1. Users Table (for both Patient & Doctor authentication)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT NOT NULL CHECK(role IN ('patient', 'doctor')),
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        mobile TEXT NOT NULL,
        city TEXT NOT NULL,
        age INTEGER DEFAULT 25,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # 2. Doctors Table (Doctor professional details)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS doctors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE NOT NULL,
        hospital_name TEXT NOT NULL,
        address TEXT NOT NULL,
        city TEXT NOT NULL,
        license_no TEXT NOT NULL,
        ug_degree TEXT NOT NULL,
        pg_degree TEXT NOT NULL,
        is_verified INTEGER DEFAULT 1,
        weekly_capacity INTEGER DEFAULT 15,
        morning_slot TEXT DEFAULT '10:00 AM - 01:00 PM',
        evening_slot TEXT DEFAULT '04:00 PM - 07:00 PM',
        contact_person TEXT DEFAULT 'Hospital Reception / Front Desk',
        reception_phone TEXT,
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
    )
    """)
    
    # 3. Doctor Unavailability Dates (manual leaves)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS doctor_unavailability (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        doctor_id INTEGER NOT NULL,
        unavailable_date TEXT NOT NULL,
        reason TEXT,
        FOREIGN KEY (doctor_id) REFERENCES doctors (id) ON DELETE CASCADE,
        UNIQUE(doctor_id, unavailable_date)
    )
    """)
    
    # 4. Appointments Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER NOT NULL,
        doctor_id INTEGER NOT NULL,
        appointment_date TEXT NOT NULL,
        time_slot TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'accepted', 'rejected', 'completed')),
        patient_notes TEXT,
        venue TEXT,
        contact_person TEXT,
        contact_phone TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES users (id) ON DELETE CASCADE,
        FOREIGN KEY (doctor_id) REFERENCES doctors (id) ON DELETE CASCADE
    )
    """)
    
    # 5. Diagnosis History Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS diagnosis_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER NOT NULL,
        image_filename TEXT NOT NULL,
        prediction TEXT NOT NULL,
        confidence REAL NOT NULL,
        severity TEXT,
        details TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES users (id) ON DELETE CASCADE
    )
    """)
    
    conn.commit()
    seed_initial_data(conn)
    conn.close()

def seed_initial_data(conn):
    cursor = conn.cursor()
    
    # Check if doctors are already seeded
    cursor.execute("SELECT COUNT(*) FROM doctors")
    if cursor.fetchone()[0] > 0:
        return
        
    print("[INFO] Seeding initial doctors and test accounts...")
    
    # Default Doctor 1: Dharwad Specialist 1
    cursor.execute("""
        INSERT INTO users (role, username, password_hash, first_name, last_name, mobile, city, age)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, ('doctor', 'dr_sharma', generate_password_hash('doctor123'), 'Rajesh', 'Sharma', '9845123456', 'Dharwad', 46))
    doc1_user_id = cursor.lastrowid
    
    cursor.execute("""
        INSERT INTO doctors (user_id, hospital_name, address, city, license_no, ug_degree, pg_degree, is_verified, weekly_capacity, morning_slot, evening_slot, contact_person, reception_phone)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (doc1_user_id, 'SDM College of Medical Sciences & Hospital', 'Manjushree Nagar, Sattur, Dharwad, Karnataka 580009', 'Dharwad', 'KMC-54219', 'MBBS - KIMS Hubli', 'MD Dermatology - BMCRI Bangalore', 1, 12, '09:30 AM - 01:00 PM', '04:30 PM - 07:30 PM', 'Sister Sunita (Skin Dept Desk)', '0836-2477777'))
    
    # Default Doctor 2: Dharwad Specialist 2
    cursor.execute("""
        INSERT INTO users (role, username, password_hash, first_name, last_name, mobile, city, age)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, ('doctor', 'dr_priya', generate_password_hash('doctor123'), 'Priya', 'Kulkarni', '9880198765', 'Dharwad', 39))
    doc2_user_id = cursor.lastrowid
    
    cursor.execute("""
        INSERT INTO doctors (user_id, hospital_name, address, city, license_no, ug_degree, pg_degree, is_verified, weekly_capacity, morning_slot, evening_slot, contact_person, reception_phone)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (doc2_user_id, 'DermaCare Skin & Laser Clinic', 'PB Road, Near Jubilee Circle, Dharwad, Karnataka 580001', 'Dharwad', 'KMC-61882', 'MBBS - JNMC Belagavi', 'DVD, DNB Dermatology - AIIMS', 1, 10, '10:00 AM - 01:30 PM', '05:00 PM - 08:00 PM', 'Mr. Ramesh (Clinic Manager)', '0836-2741122'))

    # Default Doctor 3: Hubli Specialist
    cursor.execute("""
        INSERT INTO users (role, username, password_hash, first_name, last_name, mobile, city, age)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, ('doctor', 'dr_anand', generate_password_hash('doctor123'), 'Anand', 'Patil', '9448135790', 'Hubli', 48))
    doc3_user_id = cursor.lastrowid
    
    cursor.execute("""
        INSERT INTO doctors (user_id, hospital_name, address, city, license_no, ug_degree, pg_degree, is_verified, weekly_capacity, morning_slot, evening_slot, contact_person, reception_phone)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (doc3_user_id, 'KIMS Karnataka Institute of Medical Sciences', 'Vidyanagar, Hubli, Karnataka 580022', 'Hubli', 'KMC-42901', 'MBBS - KIMS Hubli', 'MD Dermatology, Venereology & Leprosy', 1, 15, '09:00 AM - 01:00 PM', '03:30 PM - 06:30 PM', 'OPD Registration Desk No. 4', '0836-2272044'))

    # Default Doctor 4: Bangalore Specialist
    cursor.execute("""
        INSERT INTO users (role, username, password_hash, first_name, last_name, mobile, city, age)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, ('doctor', 'dr_mehta', generate_password_hash('doctor123'), 'Vikram', 'Mehta', '9900123987', 'Bangalore', 52))
    doc4_user_id = cursor.lastrowid
    
    cursor.execute("""
        INSERT INTO doctors (user_id, hospital_name, address, city, license_no, ug_degree, pg_degree, is_verified, weekly_capacity, morning_slot, evening_slot, contact_person, reception_phone)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (doc4_user_id, 'Manipal Hospital Dermatology Center', '98 HAL Airport Rd, Kodihalli, Bengaluru 560017', 'Bangalore', 'KMC-38765', 'MBBS - St. John Medical College', 'MD Dermatology - PGIMER Chandigarh', 1, 20, '10:00 AM - 02:00 PM', '04:00 PM - 08:00 PM', 'Coordinator Aarti (Derma Suite 302)', '080-25024444'))

    # Default Patient 1
    cursor.execute("""
        INSERT INTO users (role, username, password_hash, first_name, last_name, mobile, city, age)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, ('patient', 'patient_john', generate_password_hash('patient123'), 'John', 'Dharwadkar', '9740112233', 'Dharwad', 28))
    
    conn.commit()
    print("[INFO] Initial database seed completed successfully.")

if __name__ == "__main__":
    init_db()
