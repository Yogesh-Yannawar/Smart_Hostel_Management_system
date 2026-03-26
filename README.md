# SRTMU Hostel Management System — Django

**Swami Ramanand Teerth Marathwada University, Nanded**

## Requirements
- Python 3.10+
- Django 4.2.7
- SQLite (default)

---

## Setup & Run

```bash
# 1. Extract the archive
tar -xzf srtmu_hostel.tar.gz
cd srtmu_hostel

# 2. Create a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Apply migrations (database already included with sample data)
python manage.py migrate

# 5. Load sample data (skip if db.sqlite3 is present)
python manage.py load_sample_data

# 6. Run the server
python manage.py runserver

# Open in browser → http://127.0.0.1:8000/
```

---

## Admin Panel
URL: http://127.0.0.1:8000/admin/
- Username: `admin`
- Password: `admin@123`

---

## Features

### 👤 Student Management
- Add / Edit / Delete students
- Photo upload
- Full academic & guardian info
- Hostel & room assignment

### 📄 Document Upload (per student)
| Document | Field |
|---|---|
| 10th Marksheet | Select + Upload file |
| 12th Marksheet | Select + Upload file |
| UG Marksheet | Select + Upload file |
| Income Certificate | Select + Upload file |
| Caste Certificate | Select + Upload file |
| Aadhaar Card | Select + Upload file |
| Domicile Certificate | Select + Upload file |
| Nationality Certificate | Select + Upload file |

- Upload PDF / JPG / PNG / DOC
- Status: Submitted / Verified / Rejected / Pending
- View / Download / Delete per file
- Missing documents highlighted in orange

### 🏠 Room Grid
- Visual room map for all 4 hostels
- Click room → see student details

### 💰 Fee Tracking
- Inline edit: Status, Amount, Paid Date
- Export CSV

### 🔨 Damage Complaints
- File / Edit / Delete complaints
- Status update (Open → In Progress → Resolved)

### 📋 Leave Management
- Apply / Approve / Reject leaves

### 📊 Export / Reports
- Filter by hostel, category, fee status
- Export students CSV
- Export damage CSV
- Category & hostel breakdown

---

## Project Structure
```
srtmu_hostel/
├── manage.py
├── requirements.txt
├── db.sqlite3              ← SQLite database (with sample data)
├── srtmu_project/
│   ├── settings.py
│   └── urls.py
├── hostel/
│   ├── models.py           ← Student, Document, Complaint, Leave
│   ├── views.py
│   ├── forms.py
│   ├── urls.py
│   ├── admin.py
│   └── management/commands/load_sample_data.py
├── templates/hostel/       ← All HTML templates
└── media/                  ← Uploaded files
```
