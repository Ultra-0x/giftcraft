import os
from pathlib import Path

from django.contrib import admin
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import path
from django.utils.text import capfirst

from .forms import IMAGE_EXTENSIONS, BulkDeliveryMediaUploadForm
from .models import CustomerReview, DeliveryMedia


@admin.register(CustomerReview)
class CustomerReviewAdmin(admin.ModelAdmin):
    list_display = ("reviewer_name", "occasion", "rating", "is_approved", "created_at")
    list_filter = ("is_approved", "occasion", "rating")
    list_editable = ("is_approved",)
    search_fields = ("reviewer_name", "comment")
    readonly_fields = ("created_at", "publication_consent")


@admin.register(DeliveryMedia)
class DeliveryMediaAdmin(admin.ModelAdmin):
    change_list_template = "admin/showcase/deliverymedia/change_list.html"
    list_display = ("title", "media_type", "is_published", "display_order", "created_at")
    list_filter = ("is_published",)
    search_fields = ("title", "caption")
    list_editable = ("is_published", "display_order")
    readonly_fields = ("created_at",)

    def get_urls(self):
        custom_urls = [
            path(
                "bulk-upload/",
                self.admin_site.admin_view(self.bulk_upload_view),
                name="showcase_deliverymedia_bulk_upload",
            ),
        ]
        return custom_urls + super().get_urls()

    def bulk_upload_view(self, request):
        form = BulkDeliveryMediaUploadForm(request.POST or None, request.FILES or None)
        if request.method == "POST" and form.is_valid():
            uploads = form.cleaned_data["media_files"]
            title_prefix = form.cleaned_data["title_prefix"].strip()
            caption = form.cleaned_data["caption"]
            start_order = form.cleaned_data["display_order"] or 0
            items = []

            for index, upload in enumerate(uploads, start=1):
                extension = Path(upload.name).suffix.lower().lstrip(".")
                if title_prefix:
                    title = title_prefix if len(uploads) == 1 else f"{title_prefix} {index}"
                else:
                    title = Path(upload.name).stem.replace("_", " ").replace("-", " ").strip()
                    title = capfirst(title) or "Client delivery"

                item = DeliveryMedia(
                    title=title[:120],
                    caption=caption,
                    is_published=form.cleaned_data["is_published"],
                    display_order=start_order + index - 1,
                )
                if extension in IMAGE_EXTENSIONS:
                    item.image = upload
                else:
                    item.video = upload

                upload.seek(0)
                try:
                    item.full_clean()
                except ValidationError as error:
                    form.add_error(None, f"{upload.name}: {'; '.join(error.messages)}")
                else:
                    upload.seek(0)
                    items.append(item)

            if not form.errors:
                with transaction.atomic():
                    for item in items:
                        item.save()
                self.message_user(
                    request,
                    f"{len(items)} delivery item(s) uploaded.",
                    level=messages.SUCCESS,
                )
                return redirect("admin:showcase_deliverymedia_changelist")

        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "title": "Upload multiple delivery items",
            "form": form,
        }
        return render(request, "admin/showcase/deliverymedia/bulk_upload.html", context)

    @admin.display(description="Media type")
    def media_type(self, obj):
        return "Image" if obj.image else "Video"
