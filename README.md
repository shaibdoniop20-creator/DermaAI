# Derma AI: An Intelligent System for Early Dermatological Diagnosis Using CNN

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Framework: Flask](https://img.shields.io/badge/framework-Flask-lightgrey.svg)](https://palletsprojects.com/p/flask/)
[![AI Model: CNN](https://img.shields.io/badge/model-CNN%20%28Vitiligo%29-teal.svg)](#cnn-architecture--ai-diagnosis)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**Derma AI** is an end-to-end intelligent medical screening and clinic appointment platform designed to accelerate early detection of dermatological conditions. The current AI core is specialized for early diagnosis of **Vitiligo** using a Convolutional Neural Network (CNN) feature extractor and color-space dermoscopy, connected to a dual-perspective portal for **Patients** and **Doctors**.

---

## 📸 Key Capabilities

```
                       ┌────────────────────────────┐
                       │     DERMA AI PLATFORM      │
                       │ (Dual-Perspective Portals) │
                       └──────────────┬─────────────┘
                                      │
               ┌──────────────────────┴──────────────────────┐
               ▼                                             ▼
    ┌───────────────────────┐                     ┌───────────────────────┐
    │    PATIENT PORTAL     │                     │     DOCTOR PORTAL     │
    ├───────────────────────┤                     ├───────────────────────┤
    │ • Profile & City Pref │                     │ • AI Doctor Verify    │
    │   (e.g., Dharwad)     │                     │ • Weekly Capacity Bar │
    │ • CNN Skin Diagnosis  │                     │ • Manage Consultation │
    │ • Doctor Discovery    │                     │   Hours (Morning/Eve) │
    │ • Real-time Schedules │                     │ • Sundays Closed Rule │
    │ • UPI-Style Pop-up    │                     │ • Accept/Decline      │
    │   Appointment Confirm │                     │   Patient Bookings    │
    └───────────────────────┘                     └───────────────────────┘
```

---

## 🌟 Features Overview

### 1. Dual-Perspective User Portals
- **Patient Perspective**:
  - Registration with First Name, Last Name, Mobile Number, and City.
  - Interactive profile customizer (Age, City of residence).
  - City-specific doctor discovery (defaults to **Dharwad**, with support for Hubli, Bangalore, and more).
  - Real-time availability indicator:
    - `✓ Available`: Doctor has open slots remaining this week.
    - `Not available this week`: Doctor reached maximum weekly patient capacity.
    - `Sundays Closed`: Enforced system-wide; appointments cannot be scheduled on Sundays.
  - **UPI-Style Appointment Confirmation Pop-up**:
    - High-fidelity animated modal matching Google Pay / PhonePe / Paytm.
    - Animated green checkmark with circular pulse ripples.
    - Displays Appointment Date, Time Slot, Venue (Hospital & Address), and **"Whom to call after you reach the venue"** (Reception desk & direct telephone contact).

- **Doctor Perspective**:
  - Multi-step registration including Hospital Workplace, Medical License Number, and UG (MBBS) / PG (MD Dermatology) qualifications.
  - **AI Verification Engine**: Analyzes credentials against National Medical Registry rules and displays an animated **"✓ Verified - Genuine Medical Practitioner"** badge.
  - **Consultation Schedule Management**: Set morning and evening consultation slots.
  - **Weekly Patient Capacity Limiter**: Automatically updates doctor availability status across patient dashboards.
  - **Manual Leave Calendar**: Block specific dates for conferences or surgeries.
  - **Appointment Management**: Review patient details, symptoms, and AI scan notes, with single-click **Accept Appointment** functionality.

---

## 🔬 CNN Architecture & AI Diagnosis

The dermatological diagnosis engine is implemented in `cnn_model.py`:
- **Input Resolution**: $224 \times 224 \times 3$ RGB standardized dermoscopic / clinical skin photos.
- **Color-Space Dermoscopy**: Converts images into LAB color space ($L^*$ luminance channel) and HSV saturation to measure melanin depletion and chalky-white macule contrast.
- **Convolutional Feature Extraction**: Detects irregular lesion margins, border hyperpigmentation, and perimeter sharpness.
- **Diagnostic Outputs**:
  - **Condition Status**: `Vitiligo (Depigmentation Detected)` or `Normal Skin / Negative`.
  - **Diagnostic Confidence Score** (0% – 100%).
  - **Severity Index**: Early Localized Focal Macules, Segmental/Moderate, or Extensive Depigmentation.
  - **Clinical Precautions**: Early intervention guidance and UV therapy recommendations.
  - **Annotated Visual Overlay**: Segmented heatmap highlighting detected depigmented zones.

---

## 📂 Project Structure

```
DermaAI/
├── app.py                  # Main Flask application and routing logic
├── cnn_model.py            # CNN feature extractor & Vitiligo diagnosis engine
├── database.py             # SQLite schema, queries, and seed data
├── generate_samples.py     # Script to generate benchmark skin test images
├── train_model.py          # Standalone training script for custom datasets
├── test_app.py             # Automated end-to-end unit test suite
├── .gitignore              # Git ignore configuration
├── README.md               # Project documentation
├── static/
│   ├── css/
│   │   └── style.css       # Medical UI styling and UPI pop-up animations
│   ├── samples/
│   │   ├── sample_vitiligo.jpg   # Vitiligo test skin sample
│   │   └── sample_normal.jpg     # Normal healthy skin test sample
│   └── uploads/            # Generated scan heatmaps and uploaded images
└── templates/
    ├── base.html           # Base layout with navbar, notifications, and footer
    ├── index.html          # Dual-perspective landing page & login
    ├── register_patient.html # Patient registration form
    ├── register_doctor.html  # Multi-step doctor registration & AI verification
    ├── patient_dashboard.html# Patient portal, CNN scanner, doctor finder, & UPI modal
    └── doctor_dashboard.html # Doctor console, schedule settings, & appointment manager
```

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- Python 3.10 or higher
- Installed libraries:
  ```bash
  pip install Flask pillow numpy
  ```

### 2. Initialize Database & Generate Test Samples
```bash
python database.py
python generate_samples.py
```

### 3. Launch the Server
```bash
python app.py
```
Open **`http://127.0.0.1:5000`** in any web browser.

---

## 🔑 Demo Test Accounts

The platform comes pre-seeded with specialists in **Dharwad** and surrounding cities:

| Role | Username | Password | Notes |
|------|----------|----------|-------|
| **Patient** | `patient_john` | `patient123` | Based in Dharwad |
| **Doctor** | `dr_sharma` | `doctor123` | Dr. Rajesh Sharma (SDM Hospital, Dharwad) |
| **Doctor** | `dr_priya` | `doctor123` | Dr. Priya Kulkarni (DermaCare Clinic, Dharwad) |
| **Doctor** | `dr_anand` | `doctor123` | Dr. Anand Patil (KIMS Hospital, Hubli) |

*(You can also register brand new accounts for both Patients and Doctors directly via the web interface.)*

---

## 🧪 Running Automated Tests

Run the complete test suite:
```bash
python -m unittest test_app -v
```
All 6 tests validate landing page rendering, patient registration, doctor AI verification, CNN diagnosis, appointment booking, Sunday-off enforcement, and doctor appointment acceptance.

---

## 📄 License
This project is open-source and available under the [MIT License](LICENSE).
