import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app import app

def test_all_views():
    client = app.test_client()
    
    # 1. Landing page
    res = client.get("/")
    assert res.status_code == 200, f"GET / failed: {res.status_code}"
    assert b"Derma AI" in res.data
    assert b"data-liquid-glass" in res.data
    print("[OK] Landing page rendered with Liquid Glass attributes")

    # 2. Patient registration page
    res = client.get("/register/patient")
    assert res.status_code == 200, f"GET /register/patient failed: {res.status_code}"
    assert b"Create Patient Account" in res.data
    assert b"data-liquid-glass" in res.data
    print("[OK] Patient registration page rendered")

    # 3. Doctor registration page
    res = client.get("/register/doctor")
    assert res.status_code == 200, f"GET /register/doctor failed: {res.status_code}"
    assert b"Doctor Registration" in res.data
    assert b"startAIVerification" in res.data
    assert b"data-liquid-glass" in res.data
    print("[OK] Doctor registration page rendered with AI verification step control")

    # 4. Doctor AI Verification API (actual backend endpoint)
    res = client.post("/api/verify-doctor", json={
        "license_no": "KMC-98124",
        "ug_degree": "MBBS - KIMS Hubli",
        "pg_degree": "MD Dermatology - BMCRI",
        "hospital_name": "SDM Hospital Dharwad"
    })
    assert res.status_code == 200, f"POST /api/verify-doctor failed: {res.status_code}"
    data = res.get_json()
    assert data["verified"] is True, f"Expected verified=True, got: {data}"
    print(f"[OK] AI Verification API: verified=True, council={data.get('registry_details', {}).get('council', 'N/A')}")

    # 5. Register a fresh patient, login, and verify patient dashboard
    client.post("/register/patient", data={
        'first_name': 'Ravi', 'last_name': 'Kumar', 'mobile': '9876543210',
        'city': 'Dharwad', 'age': '30', 'username': '_verify_patient_1',
        'password': 'testpass1', 'confirm_password': 'testpass1'
    })
    res = client.post("/login", data={
        "role": "patient", "username": "_verify_patient_1", "password": "testpass1"
    }, follow_redirects=True)
    assert res.status_code == 200, f"Patient login failed: {res.status_code}"
    assert b"Patient Portal" in res.data, "Patient dashboard title not found"
    assert b"CNN" in res.data, "CNN section not found in patient dashboard"
    assert b"scanner-container" in res.data, "Scanner workspace not found in patient dashboard"
    assert b"data-liquid-glass" in res.data, "Liquid Glass attributes missing in patient dashboard"
    print("[OK] Patient dashboard rendered: Patient Portal + CNN scanner + Liquid Glass confirmed")

    # 6. Logout
    res = client.get("/logout", follow_redirects=True)
    assert res.status_code == 200
    print("[OK] Logout succeeded and redirected to home")

    # 7. Register a fresh doctor, login, and verify doctor dashboard
    client.post("/register/doctor", data={
        'first_name': 'Anand', 'last_name': 'Murthy', 'mobile': '8765432109',
        'city': 'Dharwad', 'hospital_name': 'SDM Hospital',
        'address': '123, PB Road, Dharwad 580001',
        'license_no': 'KMC-72914', 'ug_degree': 'MBBS - KIMS Hubli 2014',
        'pg_degree': 'MD Dermatology - BMCRI 2018',
        'username': '_verify_doctor_1', 'password': 'testpass1', 'confirm_password': 'testpass1'
    })
    res = client.post("/login", data={
        "role": "doctor", "username": "_verify_doctor_1", "password": "testpass1"
    }, follow_redirects=True)
    assert res.status_code == 200, f"Doctor login failed: {res.status_code}"
    assert b"Doctor Console" in res.data, "Doctor console title not found"
    assert b"Weekly Intake Monitor" in res.data, "Capacity monitor not found in doctor dashboard"
    assert b"Patient Appointment Requests" in res.data, "Appointments section not found"
    assert b"data-liquid-glass" in res.data, "Liquid Glass attributes missing in doctor dashboard"
    assert b"doctor-header" in res.data, "Doctor header section not found"
    print("[OK] Doctor dashboard rendered: Console + Capacity Monitor + Appointments + Liquid Glass confirmed")

    print("\n" + "="*60)
    print("ALL 7 RUNTIME TEMPLATE TESTS PASSED")
    print("="*60)

if __name__ == "__main__":
    test_all_views()
