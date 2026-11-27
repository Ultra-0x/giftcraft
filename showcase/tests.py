import tempfile
from io import BytesIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import DeliveryMedia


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
