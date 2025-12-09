# 1. Create and activate a virtual environment (optional but recommended)
python -m venv venv
venv\Scripts\activate  # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply migrations
python manage.py migrate

# 4. Create a superuser for admin access
python manage.py createsuperuser

# 5. Run the development server
python manage.py runserver
