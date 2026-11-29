from django.contrib import messages
from django.shortcuts import redirect, render

from .forms import CustomerReviewForm
from .models import CustomerReview


def review_list(request):
    form = CustomerReviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request,
            "Thank you for sharing your experience! Your review will appear after our team approves it.",
        )
        return redirect("showcase:review_list")

    reviews = CustomerReview.objects.filter(is_approved=True)
    return render(
        request,
        "showcase/reviews.html",
        {"form": form, "reviews": reviews},
    )
