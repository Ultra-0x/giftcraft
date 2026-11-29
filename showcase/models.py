from django.core.exceptions import ValidationError
from django.core.validators import (
    FileExtensionValidator,
    MaxLengthValidator,
    MaxValueValidator,
    MinValueValidator,
)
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


class CustomerReview(models.Model):
    OCCASION_CHOICES = [
        ("birthday", "Birthday"),
        ("wedding", "Wedding"),
        ("anniversary", "Anniversary"),
        ("valentine", "Valentine's Day"),
        ("baby_shower", "Childbirth & Baby Shower"),
        ("vacation", "Vacation & Getaway"),
        ("other", "Other"),
    ]

    reviewer_name = models.CharField(max_length=80)
    occasion = models.CharField(max_length=20, choices=OCCASION_CHOICES)
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(validators=[MaxLengthValidator(1500)])
    publication_consent = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Customer review"
        verbose_name_plural = "Customer reviews"

    def __str__(self):
        return f"{self.reviewer_name} - {self.get_occasion_display()} ({self.rating}/5)"
