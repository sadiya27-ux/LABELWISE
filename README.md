# LabelWise – Food Ingredient Risk Analyzer

LabelWise is a web-based food ingredient analysis application developed using Python and Flask. It helps users understand packaged food labels by identifying ingredients, detecting allergen declarations, analyzing ingredient-related risks, and generating downloadable PDF reports.

## Features

- User registration and login
- Food label image upload
- OCR-based ingredient text extraction
- Ingredient identification and analysis
- Allergen declaration detection
- Ingredient risk classification
- Dietary profile management
- Nutrition information extraction
- Analysis history
- Downloadable PDF reports
- Product management
- Administrator dashboard

## Technology Stack

**Backend:** Python, Flask

**Frontend:** HTML, CSS, JavaScript, Bootstrap

**Database:** SQLite, Flask-SQLAlchemy

**Image Processing:** OpenCV, Pillow

**OCR:** Tesseract OCR, Pytesseract

**Data Processing:** NumPy, Pandas

**PDF Generation:** ReportLab

## Project Structure

```text
food_ingredient_risk_analyzer/
│
├── app/
│   ├── data/
│   ├── routes/
│   ├── services/
│   ├── static/
│   └── templates/
│
├── tests/
├── instance/
├── config.py
├── run.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Installation

### 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
cd food_ingredient_risk_analyzer
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Tesseract OCR

Install Tesseract OCR separately and ensure it is available through the system PATH.

### 5. Configure environment variables

Create a `.env` file using `.env.example` as a reference.

Configure a secure SECRET_KEY, database URL and required email settings.

### 6. Run the application

```bash
python run.py
```

Open:

```text
http://127.0.0.1:5000
```

## Running Tests

Run the automated test suite:

```bash
python -m pytest -q
```

## Deployment Notes

Production deployment requires:

- A production WSGI server such as Gunicorn
- Tesseract OCR installed on the hosting environment
- Secure environment variables
- Persistent database storage
- Persistent storage for uploaded images and generated PDF reports

The hosting environment must preserve user accounts, analysis history, product images and generated reports.

## Security

- Password-protected user accounts
- Role-based access control
- CSRF protection
- Secure filename handling
- Ownership verification for PDF downloads
- Environment-based secret configuration

## Project Information

**Project:** LabelWise – Food Ingredient Risk Analyzer

**Framework:** Flask

**Language:** Python

**Project Type:** Web Application

**Purpose:** Food ingredient and allergen analysis

---

Developed as a BCA final-year project.