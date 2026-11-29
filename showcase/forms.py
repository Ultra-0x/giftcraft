import os

from django import forms
from django.core.exceptions import ValidationError
from django.forms import Textarea

from .models import CustomerReview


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


class CustomerReviewForm(forms.ModelForm):
    comment = forms.CharField(
        max_length=1500,
        widget=Textarea(attrs={"class": "form-control", "rows": 5, "maxlength": 1500}),
    )
    rating = forms.TypedChoiceField(
        choices=[
            (5, "5 - Loved it"),
            (4, "4 - Great"),
            (3, "3 - Good"),
            (2, "2 - Could be better"),
            (1, "1 - Disappointed"),
        ],
        coerce=int,
        widget=forms.RadioSelect,
        label="How would you rate your experience?",
    )
    publication_consent = forms.BooleanField(
        label="I agree that GIFT CRAFT may publish this review on its website.",
        required=True,
    )
    website = forms.CharField(
        required=False,
        widget=forms.HiddenInput,
    )

    class Meta:
        model = CustomerReview
        fields = ["reviewer_name", "occasion", "rating", "comment"]
        widgets = {
            "reviewer_name": forms.TextInput(
                attrs={"class": "form-control", "autocomplete": "name"}
            ),
            "occasion": forms.Select(attrs={"class": "form-select"}),
        }
        labels = {
            "reviewer_name": "Name to display",
            "occasion": "What did you celebrate?",
            "comment": "Your review",
        }
        help_texts = {
            "reviewer_name": "Use the name or first name you would like shown publicly.",
            "comment": "Share what you liked about your GIFT CRAFT experience (up to 1,500 characters).",
        }

    def clean_website(self):
        website = self.cleaned_data["website"]
        if website:
            raise forms.ValidationError("Unable to submit this review.")
        return website

    def save(self, commit=True):
        review = super().save(commit=False)
        review.publication_consent = self.cleaned_data["publication_consent"]
        if commit:
            review.save()
        return review
