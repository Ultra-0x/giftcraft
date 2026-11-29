import tempfile
from io import BytesIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import CustomerReview, DeliveryMedia


TEST_STORAGES = {
    **settings.STORAGES,
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}


@override_settings(STORAGES=TEST_STORAGES)
class DeliveryMediaAdminTests(TestCase):
    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser(
            username="showcase-admin",
            email="admin@example.com",
            password="test-password",
        )
        self.client.force_login(self.admin_user)

    def test_staff_admin_can_open_delivery_gallery_upload_form(self):
        response = self.client.get(reverse("admin:showcase_deliverymedia_bulk_upload"))
        changelist = self.client.get(reverse("admin:showcase_deliverymedia_changelist"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="media_files"')
        self.assertContains(response, "multiple")
        self.assertContains(
            changelist,
            reverse("admin:showcase_deliverymedia_bulk_upload"),
        )

    def test_gallery_item_requires_exactly_one_media_file(self):
        with self.assertRaises(ValidationError):
            DeliveryMedia(title="Empty item").clean()

        with self.assertRaises(ValidationError):
            DeliveryMedia(
                title="Ambiguous item",
                image="delivery_gallery/images/photo.jpg",
                video="delivery_gallery/videos/clip.mp4",
            ).clean()

        DeliveryMedia(
            title="Video item",
            video="delivery_gallery/videos/clip.mp4",
        ).clean()

    def test_staff_admin_can_upload_a_video_and_an_image(self):
        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color="red").save(image_buffer, format="PNG")

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                video_response = self.client.post(
                    reverse("admin:showcase_deliverymedia_add"),
                    {
                        "title": "Client video",
                        "caption": "",
                        "image": "",
                        "video": SimpleUploadedFile(
                            "delivery.mp4",
                            b"test video bytes",
                            content_type="video/mp4",
                        ),
                        "is_published": "on",
                        "display_order": "0",
                        "_save": "Save",
                    },
                )
                image_response = self.client.post(
                    reverse("admin:showcase_deliverymedia_add"),
                    {
                        "title": "Client photo",
                        "caption": "",
                        "image": SimpleUploadedFile(
                            "delivery.png",
                            image_buffer.getvalue(),
                            content_type="image/png",
                        ),
                        "video": "",
                        "is_published": "on",
                        "display_order": "0",
                        "_save": "Save",
                    },
                )

                self.assertEqual(video_response.status_code, 302)
                self.assertEqual(image_response.status_code, 302)
                self.assertTrue(DeliveryMedia.objects.get(title="Client video").video)
                self.assertTrue(DeliveryMedia.objects.get(title="Client photo").image)

    def test_staff_admin_can_upload_multiple_media_files_together(self):
        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color="red").save(image_buffer, format="PNG")

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post(
                    reverse("admin:showcase_deliverymedia_bulk_upload"),
                    {
                        "title_prefix": "Client delivery",
                        "caption": "A thoughtful package.",
                        "is_published": "on",
                        "display_order": "0",
                        "media_files": [
                            SimpleUploadedFile(
                                "delivery.mp4",
                                b"test video bytes",
                                content_type="video/mp4",
                            ),
                            SimpleUploadedFile(
                                "delivery.png",
                                image_buffer.getvalue(),
                                content_type="image/png",
                            ),
                        ],
                    },
                )

                self.assertEqual(response.status_code, 302)
                self.assertEqual(DeliveryMedia.objects.count(), 2)
                self.assertTrue(DeliveryMedia.objects.get(title="Client delivery 1").video)
                self.assertTrue(DeliveryMedia.objects.get(title="Client delivery 2").image)

    def test_bulk_upload_rejects_unsupported_files_without_partial_saves(self):
        response = self.client.post(
            reverse("admin:showcase_deliverymedia_bulk_upload"),
            {
                "title_prefix": "Client delivery",
                "media_files": [
                    SimpleUploadedFile("valid.mp4", b"video", content_type="video/mp4"),
                    SimpleUploadedFile("notes.txt", b"not media", content_type="text/plain"),
                ],
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Unsupported file type")
        self.assertEqual(DeliveryMedia.objects.count(), 0)


@override_settings(STORAGES=TEST_STORAGES)
class PublicDeliveryGalleryTests(TestCase):
    def test_homepage_renders_only_published_admin_gallery_items(self):
        DeliveryMedia.objects.create(
            title="Birthday delivery",
            caption="A thoughtful package.",
            image="delivery_gallery/images/birthday.jpg",
            is_published=True,
        )
        DeliveryMedia.objects.create(
            title="Graduation delivery",
            video="delivery_gallery/videos/graduation.mp4",
            is_published=True,
        )
        DeliveryMedia.objects.create(
            title="Unpublished delivery",
            video="delivery_gallery/videos/draft.mp4",
            is_published=False,
        )

        response = self.client.get(reverse("storefront:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Birthday delivery")
        self.assertContains(response, "A thoughtful package.")
        self.assertContains(response, "/media/delivery_gallery/images/birthday.jpg")
        self.assertContains(response, "Graduation delivery")
        self.assertContains(response, "/media/delivery_gallery/videos/graduation.mp4")
        self.assertNotContains(response, "Unpublished delivery")


@override_settings(STORAGES=TEST_STORAGES)
class CustomerReviewTests(TestCase):
    def test_admin_can_open_the_moderation_list(self):
        CustomerReview.objects.create(
            reviewer_name="Pending client",
            occasion="wedding",
            rating=5,
            comment="A lovely surprise.",
            publication_consent=True,
        )
        admin = get_user_model().objects.create_superuser(
            username="review-admin",
            email="admin@example.com",
            password="test-password",
        )
        self.client.force_login(admin)

        response = self.client.get(reverse("admin:showcase_customerreview_changelist"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pending client")
        self.assertContains(response, "is_approved")

    def test_homepage_only_displays_approved_reviews(self):
        CustomerReview.objects.create(
            reviewer_name="A happy client",
            occasion="birthday",
            rating=5,
            comment="The surprise was beautifully put together.",
            publication_consent=True,
            is_approved=True,
        )
        CustomerReview.objects.create(
            reviewer_name="Pending client",
            occasion="wedding",
            rating=4,
            comment="This review is waiting for approval.",
            publication_consent=True,
        )

        response = self.client.get(reverse("storefront:home"))

        self.assertContains(response, "A happy client")
        self.assertContains(response, "The surprise was beautifully put together.")
        self.assertNotContains(response, "Pending client")
        self.assertNotContains(response, "This review is waiting for approval.")

    def test_customer_can_submit_a_review_for_moderation(self):
        response = self.client.post(
            reverse("showcase:review_list"),
            {
                "reviewer_name": "A happy client",
                "occasion": "birthday",
                "rating": "5",
                "comment": "The package was lovely and delivered with care.",
                "publication_consent": "on",
                "website": "",
            },
            follow=True,
        )

        review = CustomerReview.objects.get(reviewer_name="A happy client")
        self.assertRedirects(response, reverse("showcase:review_list"))
        self.assertContains(response, "Your review will appear after our team approves it")
        self.assertFalse(review.is_approved)
        self.assertTrue(review.publication_consent)

        page = self.client.get(reverse("showcase:review_list"))
        self.assertNotContains(page, "The package was lovely and delivered with care.")

    def test_review_submission_requires_publication_consent(self):
        response = self.client.post(
            reverse("showcase:review_list"),
            {
                "reviewer_name": "A happy client",
                "occasion": "birthday",
                "rating": "5",
                "comment": "The package was lovely and delivered with care.",
                "website": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(CustomerReview.objects.count(), 0)
        self.assertContains(response, "This field is required.")

    def test_review_honeypot_rejects_automated_submission(self):
        response = self.client.post(
            reverse("showcase:review_list"),
            {
                "reviewer_name": "Spam bot",
                "occasion": "other",
                "rating": "5",
                "comment": "Spam review",
                "publication_consent": "on",
                "website": "spam.example",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(CustomerReview.objects.count(), 0)
