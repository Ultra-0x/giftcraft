import os

from django import forms
from django.core.exceptions import ValidationError
from django.forms import Textarea


IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
VIDEO_EXTENSIONS = {"mp4", "webm"}


class BulkDeliveryMediaUploadForm(forms.Form):
    title_prefix = forms.CharField(
        max_length=100,
        required=False,
        initial="Client delivery",
        help_text="Used to name the uploaded items; edit individual titles in the gallery afterward.",
    )
    caption = forms.CharField(
        max_length=280,
        required=False,
        widget=Textarea(attrs={"rows": 3}),
    )
    is_published = forms.BooleanField(
        required=False,
        initial=True,
        label="Publish uploaded items",
    )
    display_order = forms.IntegerField(
        min_value=0,
        required=False,
        initial=0,
        help_text="The first uploaded item uses this order; each following item increments it.",
    )

    def clean(self):
        cleaned_data = super().clean()
        media_files = self.files.getlist("media_files")
        if not media_files:
            raise ValidationError("Select one or more images or videos to upload.")

        supported_extensions = IMAGE_EXTENSIONS | VIDEO_EXTENSIONS
        unsupported = [
            upload.name
            for upload in media_files
            if os.path.splitext(upload.name)[1].lower().lstrip(".") not in supported_extensions
        ]
        if unsupported:
            raise ValidationError(
                "Unsupported file type: " + ", ".join(unsupported)
                + ". Use JPG, PNG, WebP, MP4, or WebM files."
            )

        cleaned_data["media_files"] = media_files
        return cleaned_data
