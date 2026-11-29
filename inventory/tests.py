import re
from io import StringIO
from urllib.parse import parse_qs, urlparse

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import NoReverseMatch, reverse

from customers.models import Customer
from .models import Category, Product


TEST_STORAGES = {
    **settings.STORAGES,
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}


@override_settings(STORAGES=TEST_STORAGES)
class GiftCraftStorefrontTests(TestCase):
    def test_homepage_introduces_gift_craft_and_its_surprise_packages(self):
        response = self.client.get(reverse("storefront:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "GIFT CRAFT")
        self.assertContains(response, 'src="/static/img/gift-craft-logo.png"', count=2)
        self.assertContains(response, 'src="/static/img/gift-craft-header.png"')
        self.assertContains(response, 'id="giftPackageCarousel"')
        self.assertContains(response, 'aria-label="GIFT CRAFT surprise package photos"')
        self.assertContains(response, 'aria-label="Previous package photo"')
        self.assertContains(response, 'aria-label="Next package photo"')
        self.assertContains(response, 'class="carousel-item active"')
        self.assertEqual(response.content.count(b'aria-roledescription="slide"'), 16)
        for image_name in (
            "birthdays/birthday-catering-balloon.webp",
            "birthdays/birthday-cake-flowers-chocolate.webp",
            "birthdays/birthday-balloon-celebration.webp",
            "birthdays/birthday-snack-gift-box.webp",
            "birthdays/birthday-memory-cake-hamper.webp",
            "birthdays/birthday-chocolate-gift-box.webp",
            "birthdays/birthday-cake-treats.webp",
            "birthdays/birthday-keepsake-hamper.webp",
            "valentines/valentine-dinner-and-cake.webp",
            "valentines/valentine-feast-and-cake.webp",
            "valentines/valentine-balloon-roses.webp",
            "childbirth-baby-showers/welcome-baby-fruit-hamper.webp",
            "vacations-getaways/getaway-food-hamper.webp",
            "weddings-anniversaries/anniversary-room-surprise.png",
            "weddings-anniversaries/wedding-keepsake-journals.png",
            "weddings-anniversaries/romantic-gift-hamper.png",
        ):
            self.assertContains(response, f'/static/img/{image_name}')
        self.assertContains(response, 'src="/static/videos/gift-craft-feature.mp4"')
        self.assertContains(response, "<video controls autoplay muted")
        self.assertContains(response, 'aria-label="GIFT CRAFT featured video"')
        for video_number in range(1, 4):
            self.assertContains(response, f'src="/static/videos/client-delivery-{video_number}.mp4"')
            self.assertContains(response, f'aria-label="Client delivery video {video_number}"')
        self.assertContains(response, 'controls autoplay muted preload="auto"', count=4)
        self.assertContains(response, "Client deliveries")
        self.assertContains(response, 'href="/" aria-label="GIFT CRAFT home"', count=2)
        self.assertContains(response, '<span class="gift-brand-name">GIFT CRAFT</span>')
        self.assertContains(response, "Birthday")
        self.assertContains(response, "Wedding")
        self.assertContains(response, "Proposal")
        self.assertContains(response, "Holiday gifting")
        self.assertContains(response, "Business gifting")
        self.assertContains(response, "budget")
        self.assertNotContains(response, "Diagnostic testing")

    def test_navigation_destinations_are_separate_pages(self):
        home = self.client.get(reverse("storefront:home"))
        catalog = self.client.get(reverse("storefront:catalog"))
        process = self.client.get(reverse("storefront:how_it_works"))
        contact = self.client.get(reverse("storefront:contact"))
        business_gifting = self.client.get(reverse("storefront:business_gifting"))

        self.assertContains(home, 'href="/catalog/"')
        self.assertContains(home, 'href="/how-it-works/"')
        self.assertContains(home, 'href="/business-gifting/"')
        self.assertContains(home, 'href="/contact/"')
        self.assertContains(home, 'class="nav-link nav-emphasis active"')
        self.assertContains(catalog, "Birthday doorstep drop")
        self.assertContains(catalog, 'href="/business-gifting/"')
        self.assertContains(catalog, 'aria-current="page">Surprise packages</a>')
        self.assertNotContains(catalog, "A little surprise.")
        self.assertContains(process, "Three simple steps to a happy")
        self.assertContains(process, "A few common questions.")
        self.assertNotContains(process, "Birthday doorstep drop")
        self.assertContains(contact, "Tell us who")
        self.assertContains(contact, "Preferred delivery date")
        self.assertContains(contact, "Approximate budget")
        self.assertContains(contact, 'aria-current="page"')
        self.assertContains(business_gifting, "Gifting that makes")
        self.assertContains(business_gifting, 'aria-current="page">Business gifting</a>')
        self.assertContains(business_gifting, 'href="/contact/?occasion=corporate"')
        corporate_contact = self.client.get(reverse("storefront:contact"), {"occasion": "corporate"})
        self.assertEqual(corporate_contact.context["contact_form"].initial["request_type"], "corporate")
        self.assertNotContains(home, "Tell us who you’re surprising.")

    def test_catalog_occasion_link_opens_contact_with_the_occasion_selected(self):
        catalog = self.client.get(reverse("storefront:catalog"))
        contact = self.client.get(reverse("storefront:contact"), {"occasion": "holiday"})

        self.assertContains(catalog, 'href="/contact/?occasion=holiday"')
        self.assertEqual(contact.context["contact_form"].initial["request_type"], "holiday")

    def test_homepage_occasion_tags_open_whatsapp_with_prefilled_prompts(self):
        with override_settings(WHATSAPP_BUSINESS_NUMBER="2348000000000"):
            response = self.client.get(reverse("storefront:home"))

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        whatsapp_links = re.findall(r'href="(https://wa\.me/[^"]+)"', html)
        self.assertEqual(len(whatsapp_links), 7)

        messages = [
            parse_qs(urlparse(link).query)["text"][0]
            for link in whatsapp_links
        ]
        for expected_topic in (
            "anniversary",
            "holiday",
            "graduation",
            "baby shower",
            "get-well-soon",
            "business gifting",
            "happy occasion",
        ):
            self.assertTrue(
                any(expected_topic in message.lower() for message in messages),
                f"Missing WhatsApp prompt for {expected_topic}",
            )
        self.assertTrue(all(urlparse(link).path == "/2348000000000" for link in whatsapp_links))

    def test_catalog_lists_gift_occasions_without_exposing_old_inventory(self):
        category, _ = Category.objects.get_or_create(name="Gift Packages")
        Product.objects.create(
            name="Private inventory item",
            sku="PRIVATE-001",
            category=category,
            selling_price="1000.00",
            stock_quantity=1,
        )

        response = self.client.get(reverse("storefront:catalog"))

        self.assertContains(response, "Birthday doorstep drop")
        self.assertContains(response, "Wedding morning surprise")
        self.assertContains(response, "Festive surprise box")
        self.assertContains(response, "Christmas, Eid, Easter")
        self.assertContains(response, "Corporate gifting")
        self.assertContains(response, "Weddings &amp; Anniversaries")
        self.assertContains(response, 'src="/static/img/weddings-anniversaries/anniversary-room-surprise.png"')
        self.assertContains(response, 'src="/static/img/weddings-anniversaries/wedding-keepsake-journals.png"')
        self.assertContains(response, 'src="/static/img/weddings-anniversaries/romantic-gift-hamper.png"')
        self.assertContains(response, "Birthday Surprise Packages")
        for image_name in (
            "birthday-catering-balloon.webp",
            "birthday-cake-flowers-chocolate.webp",
            "birthday-balloon-celebration.webp",
            "birthday-snack-gift-box.webp",
            "birthday-memory-cake-hamper.webp",
            "birthday-chocolate-gift-box.webp",
            "birthday-cake-treats.webp",
            "birthday-keepsake-hamper.webp",
        ):
            self.assertContains(response, f'/static/img/birthdays/{image_name}')
        self.assertContains(response, "Valentine Surprise Packages")
        for image_name in (
            "valentine-dinner-and-cake.webp",
            "valentine-feast-and-cake.webp",
            "valentine-balloon-roses.webp",
        ):
            self.assertContains(response, f'/static/img/valentines/{image_name}')
        self.assertContains(response, "Childbirth &amp; Baby Showers")
        self.assertContains(
            response,
            '/static/img/childbirth-baby-showers/welcome-baby-fruit-hamper.webp',
        )
        self.assertContains(response, "Vacations &amp; Getaways")
        self.assertContains(response, '/static/img/vacations-getaways/getaway-food-hamper.webp')
        self.assertNotContains(response, "Private inventory item")
        with self.assertRaises(NoReverseMatch):
            reverse("storefront:product_detail", args=[1])
        self.assertEqual(self.client.get("/order/cart/").status_code, 404)

    def test_contact_request_shows_review_and_prefilled_whatsapp_action(self):
        with override_settings(WHATSAPP_BUSINESS_NUMBER="2348000000000"):
            response = self.client.post(
                reverse("storefront:contact_request"),
                {
                    "name": "Alex",
                    "phone": "08000000000",
                    "request_type": "wedding",
                    "recipient_name": "Jamie",
                    "preferred_date": "2026-09-12",
                    "delivery_area": "Ikeja",
                    "budget": "₦30,000–₦50,000",
                    "message": "A small surprise for our wedding guests.",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "storefront/contact_confirmation.html")
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertContains(response, "Your enquiry has not been sent yet")
        self.assertContains(response, "Review your request")

        destination = urlparse(response.context["whatsapp_url"])
        self.assertEqual(destination.netloc, "wa.me")
        self.assertEqual(destination.path, "/2348000000000")
        message = parse_qs(destination.query)["text"][0]
        self.assertIn("GIFT CRAFT", message)
        self.assertIn("Name: Alex", message)
        self.assertIn("Surprise occasion: Wedding or bridal celebration", message)
        self.assertIn("Recipient: Jamie", message)
        self.assertIn("Preferred delivery date: 2026-09-12", message)
        self.assertIn("Delivery area: Ikeja", message)
        self.assertIn("Approximate budget: ₦30,000–₦50,000", message)

    def test_contact_request_fails_clearly_until_whatsapp_is_configured(self):
        with override_settings(WHATSAPP_BUSINESS_NUMBER=""):
            response = self.client.post(
                reverse("storefront:contact_request"),
                {
                    "name": "Alex",
                    "phone": "08000000000",
                    "request_type": "birthday",
                    "message": "A birthday surprise.",
                },
            )

        self.assertEqual(response.status_code, 503)
        self.assertContains(response, "WhatsApp contact has not been configured", status_code=503)


@override_settings(STORAGES=TEST_STORAGES)
class GiftCraftContactFormValidationTests(TestCase):
    def test_invalid_contact_request_renders_form_errors(self):
        response = self.client.post(
            reverse("storefront:contact_request"),
            {
                "name": "",
                "phone": "",
                "request_type": "unknown",
                "message": "",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "This field is required.", status_code=400)


class GiftCraftCategoryTests(TestCase):
    def test_gift_categories_replace_legacy_supply_categories(self):
        categories = {
            category.name: category.description
            for category in Category.objects.all()
        }

        self.assertIn("Gift Packages", categories)
        self.assertIn("Gift Add-ons", categories)
        self.assertIn("Gift Wrapping & Presentation", categories)
        self.assertTrue(categories["Gift Packages"])
        self.assertTrue(categories["Gift Add-ons"])
        self.assertTrue(categories["Gift Wrapping & Presentation"])
        self.assertNotIn("Consumables", categories)
        self.assertNotIn("Diagnostic Equipment", categories)
        self.assertNotIn("Reagents & Kits", categories)


class SampleSeedDataTests(TestCase):
    def test_seed_command_adds_equipment_and_fictional_patients(self):
        call_command("seed_demo_data", stdout=StringIO())

        self.assertTrue(
            Product.objects.filter(
                name="Automated 3-Part Hematology Analyzer",
                category__name="Gift Packages",
            ).exists()
        )
        self.assertTrue(Customer.objects.filter(name="Patient One").exists())
