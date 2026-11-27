from django.test import RequestFactory, SimpleTestCase, override_settings

from .bot_engine import _format_location, _format_menu
from .views import _verify_webhook


class BusinessIdentityReplyTests(SimpleTestCase):
    @override_settings(
        SITE_NAME="Gift Craft",
        SITE_ADDRESS="10 Lingu Crescent, Wuse II",
        SITE_PHONE="09031908880",
        SITE_EMAIL="",
        BUSINESS_HOURS="Please contact us to confirm current opening hours",
    )
    def test_menu_uses_current_business_name(self):
        reply = _format_menu()

        self.assertIn("Gift Craft", reply)
        self.assertNotIn("Curex", reply)

    @override_settings(
        SITE_NAME="Gift Craft",
        SITE_ADDRESS="10 Lingu Crescent, Wuse II",
        SITE_PHONE="09031908880",
        SITE_EMAIL="",
        BUSINESS_HOURS="Please contact us to confirm current opening hours",
    )
    def test_location_reply_omits_unspecified_email(self):
        reply = _format_location()

        self.assertIn("10 Lingu Crescent, Wuse II", reply)
        self.assertIn("09031908880", reply)
        self.assertNotIn("@", reply)
        self.assertNotIn("Curex", reply)


class WebhookVerificationTests(SimpleTestCase):
    @override_settings(WHATSAPP_VERIFY_TOKEN="")
    def test_verification_fails_when_token_is_not_configured(self):
        request = RequestFactory().get(
            "/webhook/",
            {
                "hub.mode": "subscribe",
                "hub.verify_token": "",
                "hub.challenge": "challenge",
            },
        )

        response = _verify_webhook(request)

        self.assertEqual(response.status_code, 403)
