# Running Derma AI in Windows PowerShell (Complete Guide)

This guide provides step-by-step instructions to run, test, and manage the **Derma AI** project using Windows PowerShell.

---

## 1. Quick Start (Run the Application)

Open PowerShell and navigate to the project directory:

```powershell
cd c:\Users\irfan\project\DermaAI
```

Start the Flask web server:

```powershell
python app.py
```

You should see:
```text
 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://127.0.0.1:5000
```

Open your web browser and navigate to:
👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

*(To stop the server at any time, press `Ctrl + C` in PowerShell.)*

---

## 2. Pre-Seeded Test Credentials

| Perspective | Role | Username | Password | Notes |
|:---:|:---:|:---:|:---:|:---|
| **Patient** | Patient | `patient_john` | `patient123` | Patient living in **Dharwad** |
| **Doctor** | Dermatologist | `dr_sharma` | `doctor123` | Dr. Rajesh Sharma (SDM Hospital, **Dharwad**) |
| **Doctor** | Dermatologist | `dr_priya` | `doctor123` | Dr. Priya Kulkarni (DermaCare Clinic, **Dharwad**) |
| **Doctor** | Dermatologist | `dr_anand` | `doctor123` | Dr. Anand Patil (KIMS Hospital, Hubli) |

*(You can also use the 1-click "Use Patient" or "Use Doctor" buttons on the home page, or register a new account.)*

---

## 3. Useful PowerShell Commands Reference

### A. Run Automated Unit Tests
To verify all features (landing page, registration, AI verification, CNN diagnosis, booking, and Sunday-off rule):

```powershell
python -m unittest test_app -v
```

### B. Re-initialize Database (Reset Data)
If you ever want to reset all test bookings and restore the default seed doctors:

```powershell
python database.py
```

### C. Re-generate Dermatology Test Samples
To recreate the sample Vitiligo and normal skin images:

```powershell
python generate_samples.py
```

### D. Run the CNN Training Script
To simulate or run model training on custom skin image datasets:

```powershell
python train_model.py --epochs 5 --batch_size 16
```

---

## 4. Push Project to GitHub via PowerShell

### Step 1: Create an empty GitHub repository
1. Go to [https://github.com/new](https://github.com/new) in your browser.
2. Set repository name to: **`DermaAI`**
3. Choose Public or Private.
4. **Do NOT check "Add a README" or ".gitignore"** (they are already included).
5. Click **Create repository**.

### Step 2: Push with Git in PowerShell
In your PowerShell window:

```powershell
git push -u origin main
```

*(When prompted, complete the one-time GitHub browser login. Your project will immediately go live on GitHub!)*

---

## 5. Troubleshooting in PowerShell

### Issue: "Port 5000 is already in use"
If an older server instance is still running in the background, terminate it using:

```powershell
Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force
python app.py
```

### Issue: "git : The term 'git' is not recognized"
If opening a fresh PowerShell window that doesn't recognize Git yet, add it to your session path:

```powershell
$env:Path += ";C:\Users\irfan\AppData\Local\Programs\Git\cmd"
git --version
```

### Issue: PowerShell Script Execution Policy
If you use Python virtual environments and get a script execution restriction warning, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```
