SOLTIES WEAR - CUSTOMER MANAGEMENT UPDATE

Files:
- models.py: Replace store/models.py
- admin.py: Replace store/admin.py
- views.py: Replace store/views.py

Then run from the project folder:
    python manage.py makemigrations store
    python manage.py migrate
    python manage.py check
    python manage.py runserver

IMPORTANT:
- Back up your current project/database before replacing files.
- This update adds CustomerProfile for account-level phone/address/city.
- Existing historical orders retain their own saved delivery details.
- Guest orders have no linked customer account.
- Fonepay is still not enabled in checkout by this update.
- Admin user management assumes the standard Django User model.
- Order item edits in Admin do not automatically adjust stock quantities.
