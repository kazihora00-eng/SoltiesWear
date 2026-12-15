SOLTIES WEAR — UPDATED PROJECT
==============================

Features present
----------------
- Django clothing store with unisex categories.
- Product variants (size, color, stock) managed from Django Admin.
- Signup/login, product browsing, cart and selected-items checkout.
- Cash on Delivery order flow.
- eSewa ePay v2 integration scaffolding with HMAC signature and server-side status verification.
- Khalti KPG-2 integration scaffolding with server-side initiate and lookup verification.
- Fonepay option remains disabled until the merchant receives the exact Checkout API profile/credentials from Fonepay or the acquiring bank.
- Solties AI chat and clothing image search (requires OPENAI_API_KEY).

IMPORTANT PAYMENT NOTES
-----------------------
1. This ZIP does not contain any merchant secrets. Never paste secret keys into HTML,
   JavaScript, GitHub, or chat.
2. eSewa and Khalti options appear only when their server environment variables are set.
3. Start with sandbox credentials. Complete provider testing and merchant approval before
   switching the environment to live.
4. Fonepay Checkout is not a generic public API with one universal credential set.
   Fonepay says merchants must contact their bank/Fonepay for Checkout integration.
   Do not enable it until the bank/Fonepay supplies the merchant-specific API details.
5. COD orders confirm immediately and deduct stock. Online orders remain pending until
   the gateway response is verified server-side; stock is deducted only after verification.
6. Do not treat a browser redirect alone as proof of payment.

LOCAL SETUP (Windows PowerShell)
--------------------------------
1. Extract the ZIP.
2. Open PowerShell in the folder containing manage.py.
3. Create a virtual environment:
      py -m venv venv
4. Install packages:
      py -m pip install -r requirements.txt
5. Copy .env.example to .env and set DJANGO_SECRET_KEY.
6. Run migrations:
      py manage.py migrate
7. Create admin:
      py manage.py createsuperuser
8. Start:
      py manage.py runserver
9. Open http://127.0.0.1:8000/

PAYMENT ENVIRONMENT VARIABLES
-----------------------------
eSewa sandbox:
  ESEWA_ENV=sandbox
  ESEWA_PRODUCT_CODE= (from eSewa merchant/UAT account)
  ESEWA_SECRET_KEY= (from eSewa merchant/UAT account)

Khalti sandbox:
  KHALTI_ENV=sandbox
  KHALTI_SECRET_KEY= (from Khalti test merchant dashboard)

For production, use the live credentials issued to your merchant account and set
ESEWA_ENV=live / KHALTI_ENV=live. Never use live credentials before successful tests.

AI ENVIRONMENT VARIABLE
-----------------------
  OPENAI_API_KEY=your-server-side-key
  OPENAI_MODEL=gpt-4.1-mini

RENDER DEPLOYMENT
-----------------
Root Directory: SoltiesWear
Build Command:
  pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput
Start Command:
  gunicorn solties_config.wsgi:application --bind 0.0.0.0:$PORT

Set DJANGO_DEBUG=False, DJANGO_SECRET_KEY, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS and
the relevant provider environment variables in Render Environment. A persistent
PostgreSQL database is recommended; SQLite on an ephemeral web-service disk is not
a reliable production database.

FONEPAY ONBOARDING
------------------
Fonepay's official merchant FAQ says businesses should contact their bank/Fonepay
for Checkout integration. Ask your acquiring bank/Fonepay for the merchant API
documentation, merchant code, signing/encryption requirements, callback URLs,
and test credentials. Then those exact specifications can be added safely.
