# GIFT CRAFT — Thoughtful surprises, beautifully delivered

GIFT CRAFT is a Django storefront for planning and delivering surprise gift packages. The public
site helps customers explore ideas for birthdays, weddings, proposals, anniversaries, holidays,
graduations, new arrivals, care packages, corporate gifting and other occasions. Packages are
tailored to the recipient and the customer's budget; the team confirms availability and cost before
an order is agreed.

## Public storefront

- Home page at `/` with a featured video, client delivery videos, occasion highlights, planning steps and a custom request form.
- Package ideas at `/catalog/`; these are examples, not priced or in-stock products.
- Business gifting at `/business-gifting/` for employee, client and event enquiries.
- Planning guide at `/how-it-works/` and a separate request page at `/contact/`.
- The request form displays a review summary before opening a prefilled WhatsApp message. Customers
  must tap Send in WhatsApp for the enquiry to reach GIFT CRAFT; the website does not store the
  request.
- Homepage occasion links open WhatsApp with a message prompt tailored to that occasion.
- The public WhatsApp and phone contacts are set to the numbers shown on the GIFT CRAFT flyer and
  can be overridden with environment variables.
- Staff can add and publish delivery-gallery photos and videos in Django admin at `/admin/`.
- Customers can read and submit reviews at `/reviews/`. New reviews require publication consent and
  remain hidden until an administrator approves them under **Client showcase → Customer reviews**.

The existing staff dashboard, inventory, sales, customer and WhatsApp-bot modules were inherited
from the previous application and have not been adapted to manage GIFT CRAFT packages. Do not use
them as GIFT CRAFT operations tools until they are separately migrated.

## Setup

Requirements: Python 3.11+ and pip.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`.

Create an admin account with `python manage.py createsuperuser`, then sign in at
`http://127.0.0.1:8000/admin/` and open **Client showcase → Delivery gallery → Upload multiple media**.
Select one or more images and videos in the same upload; each file becomes an editable gallery item.
Published items appear on the homepage. Uploaded files are stored under `MEDIA_ROOT`; configure
persistent media storage and serving for production deployments.

## Configure before launch

Copy `.env.example` to `.env` to review or override the GIFT CRAFT business contact values:

- `GIFT_CRAFT_WHATSAPP_NUMBER`: WhatsApp number in international format, digits only (no `+` or
  spaces). Defaults to `2349098926346`, from the supplied flyer.
- `GIFT_CRAFT_PHONE`: public phone number; defaults to `07031829138`, from the supplied flyer.
- `GIFT_CRAFT_EMAIL` and `GIFT_CRAFT_ADDRESS`: optional business details.

For production, set a unique `DJANGO_SECRET_KEY` and `DJANGO_DEBUG=False` in your hosting
environment (for example, Vercel Environment Variables). The app refuses to start in production
without `DJANGO_SECRET_KEY`. Generate one with
`python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`.
Local development generates a temporary key automatically when debug mode is enabled. Never commit
`.env` or expose its contents.

The hero uses the supplied GIFT CRAFT flyer, and the homepage includes MP4 videos from `static/videos/`.
Occasion-card photographs are hosted by Unsplash and require an internet connection.

## Validation

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py test inventory.tests
```
