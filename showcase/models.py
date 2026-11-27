from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models


class DeliveryMedia(models.Model):
    title = models.CharField(max_length=120, default="Client delivery")
    caption = models.CharField(max_length=280, blank=True)
    image = models.ImageField(
        upload_to="delivery_gallery/images/%Y/%m/",
        blank=True,
        null=True,
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"])],
    )
    video = models.FileField(
        upload_to="delivery_gallery/videos/%Y/%m/",
        blank=True,
        null=True,
        validators=[FileExtensionValidator(["mp4", "webm"])],
    )
    is_published = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["display_order", "-created_at"]
        verbose_name = "Delivery gallery item"
        verbose_name_plural = "Delivery gallery"

    def clean(self):
        super().clean()
        if bool(self.image) == bool(self.video):
            raise ValidationError("Upload either one image or one video, not both.")

    def __str__(self):
        return self.title
