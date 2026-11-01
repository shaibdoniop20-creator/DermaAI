import unittest
import os
import json
import datetime
import database
from app import app

class DermaAITestCase(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_01_home_page_loads(self):
        """Verify landing page renders with brand title and dual role cards."""
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        content = res.get_data(as_text=True)
        self.assertIn("DERMA AI", content)
        self.assertIn("Patient Portal", content)
        self.assertIn("Doctor Portal", content)

    def test_02_patient_registration_and_login(self):
        """Test patient registration with mobile and city, followed by login."""
        unique_id = f"test_pat_{int(datetime.datetime.now().timestamp())}"
        reg_data = {
            "first_name": "Kavita",
            "last_name": "Rao",
            "mobile": "9876543210",
            "city": "Dharwad",
            "age": "24",
            "username": unique_id,
            "password": "password123",
            "confirm_password": "password123"
        }
        res = self.client.post("/register/patient", data=reg_data, follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        # Login
        login_data = {
            "role": "patient",
            "username": unique_id,
            "password": "password123"
        }
        res_login = self.client.post("/login", data=login_data, follow_redirects=True)
        self.assertEqual(res_login.status_code, 200)
        content = res_login.get_data(as_text=True)
        self.assertIn("Welcome, Kavita Rao", content)
        self.assertIn("Dharwad", content)

    def test_03_doctor_ai_verification_and_registration(self):
        """Test Doctor AI verification API and full registration flow."""
        verify_payload = {
            "first_name": "Suresh",
            "last_name": "Kamat",
            "hospital_name": "Dharwad Skin Center",
            "license_no": "KMC-99432",
            "ug_degree": "MBBS - BMCRI",
            "pg_degree": "MD Dermatology"
        }
        res_verify = self.client.post(
            "/api/verify-doctor",
            data=json.dumps(verify_payload),
            content_type="application/json"
        )
        self.assertEqual(res_verify.status_code, 200)
        v_data = json.loads(res_verify.get_data(as_text=True))
        self.assertTrue(v_data["verified"])
        self.assertEqual(v_data["badge"], "Verified")

        # Now register doctor
        unique_doc = f"dr_kamat_{int(datetime.datetime.now().timestamp())}"
        doc_reg_data = {
            "first_name": "Suresh",
            "last_name": "Kamat",
            "mobile": "9845012345",
            "city": "Dharwad",
            "hospital_name": "Dharwad Skin Center",
            "address": "Court Road, Dharwad",
            "license_no": "KMC-99432",
            "ug_degree": "MBBS - BMCRI",
            "pg_degree": "MD Dermatology",
            "username": unique_doc,
            "password": "docpassword123",
            "confirm_password": "docpassword123"
        }
        res_reg = self.client.post("/register/doctor", data=doc_reg_data, follow_redirects=True)
        self.assertEqual(res_reg.status_code, 200)

        # Login as newly registered doctor
        res_doc_login = self.client.post("/login", data={
            "role": "doctor",
            "username": unique_doc,
            "password": "docpassword123"
        }, follow_redirects=True)
        self.assertEqual(res_doc_login.status_code, 200)
        self.assertIn("Dr. Suresh Kamat", res_doc_login.get_data(as_text=True))
        self.assertIn("AI Verified Doctor", res_doc_login.get_data(as_text=True))

    def test_04_cnn_vitiligo_diagnosis(self):
        """Test CNN diagnosis endpoint with Vitiligo sample image."""
        # Log in as test patient
        self.client.post("/login", data={
            "role": "patient",
            "username": "patient_john",
            "password": "patient123"
        })

        # Run diagnosis using vitiligo sample
        res = self.client.post("/patient/diagnose", data={"sample_name": "sample_vitiligo.jpg"})
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.get_data(as_text=True))
        self.assertTrue(data["success"])
        self.assertTrue(data["is_vitiligo"])
        self.assertIn("Vitiligo", data["prediction"])
        self.assertGreater(data["confidence"], 70.0)

    def test_05_appointment_booking_and_doctor_accept(self):
        """Test patient booking an appointment and doctor accepting it."""
        # 1. Login as patient
        self.client.post("/login", data={
            "role": "patient",
            "username": "patient_john",
            "password": "patient123"
        })

        # Calculate a valid weekday date (e.g. next Tuesday or Wednesday)
        today = datetime.date.today()
        # Find next Wednesday (weekday = 2)
        days_ahead = (2 - today.weekday()) % 7
        if days_ahead <= 0:
            days_ahead += 7
        target_date = (today + datetime.timedelta(days=days_ahead)).isoformat()

        # Book appointment with Doctor 1 (Dr. Rajesh Sharma in Dharwad, id=1)
        book_res = self.client.post("/patient/book-appointment", data={
            "doctor_id": "1",
            "appointment_date": target_date,
            "time_slot": "10:00 AM - 01:00 PM (Morning)",
            "patient_notes": "Early depigmentation patch check"
        })
        self.assertEqual(book_res.status_code, 200)
        book_data = json.loads(book_res.get_data(as_text=True))
        self.assertTrue(book_data["success"])
        self.assertIn("Dr. Rajesh Sharma", book_data["doctor_name"])
        self.assertIn("SDM College", book_data["venue"])
        self.assertIn("contact_person", book_data)
        apt_id = book_data["appointment_id"]

        # 2. Login as Doctor (dr_sharma) and accept appointment
        self.client.post("/logout")
        self.client.post("/login", data={
            "role": "doctor",
            "username": "dr_sharma",
            "password": "doctor123"
        })

        accept_res = self.client.post(f"/doctor/appointment/{apt_id}/accept", follow_redirects=True)
        self.assertEqual(accept_res.status_code, 200)
        self.assertIn("Appointment accepted successfully", accept_res.get_data(as_text=True))

        # 3. Verify on patient portal that appointment is confirmed
        self.client.post("/logout")
        self.client.post("/login", data={
            "role": "patient",
            "username": "patient_john",
            "password": "patient123"
        })
        dash_res = self.client.get("/patient/dashboard")
        self.assertEqual(dash_res.status_code, 200)
        self.assertIn("Confirmed & Accepted", dash_res.get_data(as_text=True))

    def test_06_sunday_booking_prevention(self):
        """Ensure system rejects Sunday booking attempts."""
        self.client.post("/login", data={
            "role": "patient",
            "username": "patient_john",
            "password": "patient123"
        })

        today = datetime.date.today()
        # Find next Sunday (weekday = 6)
        days_to_sunday = (6 - today.weekday()) % 7
        if days_to_sunday <= 0:
            days_to_sunday += 7
        sunday_date = (today + datetime.timedelta(days=days_to_sunday)).isoformat()

        res = self.client.post("/patient/book-appointment", data={
            "doctor_id": "1",
            "appointment_date": sunday_date,
            "time_slot": "10:00 AM (Morning)",
            "patient_notes": "Sunday check"
        })
        self.assertEqual(res.status_code, 400)
        data = json.loads(res.get_data(as_text=True))
        self.assertFalse(data["success"])
        self.assertIn("Sundays", data["error"])

    def _run_sample_diagnosis(self, sample_filename):
        """Helper: login as patient_john and POST a sample diagnosis."""
        self.client.post("/login", data={
            "role": "patient",
            "username": "patient_john",
            "password": "patient123"
        })
        res = self.client.post("/patient/diagnose", data={"sample_name": sample_filename})
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.get_data(as_text=True))
        self.assertTrue(data["success"], f"Diagnosis failed for {sample_filename}: {data}")
        return data

    def test_07_cnn_acne_diagnosis(self):
        """CNN must identify the acne sample as disease_code='acne'."""
        data = self._run_sample_diagnosis("sample_acne.jpg")
        self.assertEqual(data["disease_code"], "acne", f"Expected acne, got: {data['disease_code']}")
        self.assertGreater(data["confidence"], 70.0)
        self.assertIn("probabilities", data)

    def test_08_cnn_eczema_diagnosis(self):
        """CNN must identify the eczema sample as disease_code='eczema'."""
        data = self._run_sample_diagnosis("sample_eczema.jpg")
        self.assertEqual(data["disease_code"], "eczema", f"Expected eczema, got: {data['disease_code']}")
        self.assertGreater(data["confidence"], 70.0)

    def test_09_cnn_psoriasis_diagnosis(self):
        """CNN must identify the psoriasis sample as disease_code='psoriasis'."""
        data = self._run_sample_diagnosis("sample_psoriasis.jpg")
        self.assertEqual(data["disease_code"], "psoriasis", f"Expected psoriasis, got: {data['disease_code']}")
        self.assertGreater(data["confidence"], 70.0)

    def test_10_cnn_skin_cancer_diagnosis(self):
        """CNN must flag the skin_cancer sample and set is_urgent=True."""
        data = self._run_sample_diagnosis("sample_skin_cancer.jpg")
        self.assertEqual(data["disease_code"], "skin_cancer", f"Expected skin_cancer, got: {data['disease_code']}")
        self.assertGreater(data["confidence"], 70.0)
        self.assertTrue(data.get("is_urgent"), "Skin cancer should set is_urgent=True")

    def test_11_cnn_normal_diagnosis(self):
        """CNN must identify the normal sample as disease_code='normal'."""
        data = self._run_sample_diagnosis("sample_normal.jpg")
        self.assertEqual(data["disease_code"], "normal", f"Expected normal, got: {data['disease_code']}")
        self.assertGreater(data["confidence"], 70.0)
        self.assertFalse(data.get("is_urgent", False))


if __name__ == "__main__":
    unittest.main()
