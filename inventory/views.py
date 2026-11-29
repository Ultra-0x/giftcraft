from django.contrib import messages
from django.conf import settings
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from urllib.parse import quote

from accounts.permissions import staff_required, manager_required
from .forms import ContactRequestForm, ProductForm, CategoryForm, SupplierForm, PromotionForm, RestockForm
from .models import Product, Category, Supplier, Promotion, StockMovement
from showcase.models import CustomerReview, DeliveryMedia


# ---------- Public storefront ----------


def storefront_home(request):
    delivery_gallery_items = DeliveryMedia.objects.filter(is_published=True)
    client_reviews = CustomerReview.objects.filter(is_approved=True)[:3]
    return render(request, "storefront/home.html", {
        "delivery_gallery_items": delivery_gallery_items,
        "client_reviews": client_reviews,
    })


def storefront_how_it_works(request):
    return render(request, "storefront/how_it_works.html")


def storefront_business_gifting(request):
    return render(request, "storefront/business_gifting.html")


def storefront_contact(request):
    occasion = request.GET.get("occasion")
    valid_occasions = {value for value, _ in ContactRequestForm.REQUEST_TYPE_CHOICES}
    initial = {"request_type": occasion} if occasion in valid_occasions else None
    return render(request, "storefront/contact.html", {
        "contact_form": ContactRequestForm(initial=initial),
    })


def storefront_contact_request(request):
    if request.method != "POST":
        return redirect("storefront:contact")

    form = ContactRequestForm(request.POST)
    if not form.is_valid():
        return render(request, "storefront/contact.html", {"contact_form": form}, status=400)

    if not settings.WHATSAPP_BUSINESS_NUMBER:
        return render(request, "storefront/contact.html", {
            "contact_form": form,
            "contact_error": (
                "We can’t send your request yet because GIFT CRAFT’s WhatsApp contact "
                "has not been configured. Please try again later."
            ),
        }, status=503)

    request_type = dict(form.fields["request_type"].choices)[form.cleaned_data["request_type"]]
    message_lines = [
        f"New website message request — {settings.SITE_NAME}",
        f"Name: {form.cleaned_data['name']}",
        f"Contact number: {form.cleaned_data['phone']}",
        f"Surprise occasion: {request_type}",
    ]
    optional_details = [
        ("Recipient", form.cleaned_data["recipient_name"]),
        ("Preferred delivery date", form.cleaned_data["preferred_date"]),
        ("Delivery area", form.cleaned_data["delivery_area"]),
        ("Approximate budget", form.cleaned_data["budget"]),
    ]
    message_lines.extend(
        f"{label}: {value}"
        for label, value in optional_details
        if value
    )
    message_lines.append(f"Message: {form.cleaned_data['message']}")
    message = "\n".join(message_lines)
    whatsapp_url = (
        f"https://wa.me/{settings.WHATSAPP_BUSINESS_NUMBER}?text={quote(message, safe='')}"
    )
    contact_summary = {
        "name": form.cleaned_data["name"],
        "phone": form.cleaned_data["phone"],
        "request_type": request_type,
        "recipient_name": form.cleaned_data["recipient_name"],
        "preferred_date": form.cleaned_data["preferred_date"],
        "delivery_area": form.cleaned_data["delivery_area"],
        "budget": form.cleaned_data["budget"],
        "message": form.cleaned_data["message"],
    }
    response = render(request, "storefront/contact_confirmation.html", {
        "contact_summary": contact_summary,
        "whatsapp_url": whatsapp_url,
    })
    response["Cache-Control"] = "no-store"
    return response


def storefront_catalog(request):
    return render(request, "storefront/catalog.html")


# ---------- Staff-facing inventory management ----------

@staff_required
def product_list(request):
    products = Product.objects.select_related("category", "supplier").all()
    query = request.GET.get("q", "")
    filter_type = request.GET.get("filter", "")
    if query:
        products = products.filter(Q(name__icontains=query) | Q(sku__icontains=query))
    if filter_type == "low_stock":
        products = [p for p in products if p.is_low_stock]
    elif filter_type == "expiring":
        products = [p for p in products if p.is_expiring_soon or p.is_expired]
    return render(request, "inventory/product_list.html", {
        "products": products, "query": query, "filter_type": filter_type,
    })


@staff_required
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    movements = product.stock_movements.all()[:20]
    return render(request, "inventory/product_detail.html", {"product": product, "movements": movements})


@manager_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            StockMovement.objects.create(
                product=product, quantity_change=product.stock_quantity,
                reason=StockMovement.REASON_RESTOCK, note="Initial stock", created_by=request.user,
            )
            messages.success(request, "Product added.")
            return redirect("inventory:product_list")
    else:
        form = ProductForm()
    return render(request, "inventory/product_form.html", {"form": form, "title": "Add Product"})


@manager_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Product updated.")
            return redirect("inventory:product_list")
    else:
        form = ProductForm(instance=product)
    return render(request, "inventory/product_form.html", {"form": form, "title": f"Edit {product.name}"})


@manager_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        product.delete()
        messages.success(request, "Product deleted.")
        return redirect("inventory:product_list")
    return render(request, "inventory/product_confirm_delete.html", {"product": product})


@staff_required
def product_restock(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = RestockForm(request.POST)
        if form.is_valid():
            qty = form.cleaned_data["quantity"]
            product.stock_quantity += qty
            product.save(update_fields=["stock_quantity"])
            StockMovement.objects.create(
                product=product, quantity_change=qty, reason=StockMovement.REASON_RESTOCK,
                note=form.cleaned_data.get("note", ""), created_by=request.user,
            )
            messages.success(request, f"Added {qty} units to {product.name}.")
            return redirect("inventory:product_detail", pk=pk)
    else:
        form = RestockForm()
    return render(request, "inventory/restock_form.html", {"form": form, "product": product})


@staff_required
def alerts_view(request):
    products = Product.objects.filter(is_active=True)
    low_stock = [p for p in products if p.is_low_stock]
    expiring = [p for p in products if p.is_expiring_soon and not p.is_expired]
    expired = [p for p in products if p.is_expired]
    return render(request, "inventory/alerts.html", {
        "low_stock": low_stock, "expiring": expiring, "expired": expired,
    })


# ---------- Categories & Suppliers ----------

@manager_required
def category_list(request):
    categories = Category.objects.all()
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Category added.")
            return redirect("inventory:category_list")
    else:
        form = CategoryForm()
    return render(request, "inventory/category_list.html", {"categories": categories, "form": form})


@manager_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        category.delete()
        messages.success(request, "Category deleted.")
    return redirect("inventory:category_list")


@manager_required
def supplier_list(request):
    suppliers = Supplier.objects.all()
    if request.method == "POST":
        form = SupplierForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Supplier added.")
            return redirect("inventory:supplier_list")
    else:
        form = SupplierForm()
    return render(request, "inventory/supplier_list.html", {"suppliers": suppliers, "form": form})


@manager_required
def supplier_delete(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == "POST":
        supplier.delete()
        messages.success(request, "Supplier deleted.")
    return redirect("inventory:supplier_list")


# ---------- Promotions (advertised sales) ----------

@manager_required
def promotion_list(request):
    promotions = Promotion.objects.all().prefetch_related("products")
    return render(request, "inventory/promotion_list.html", {"promotions": promotions})


@manager_required
def promotion_create(request):
    if request.method == "POST":
        form = PromotionForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Promotion created and now advertised on the storefront.")
            return redirect("inventory:promotion_list")
    else:
        form = PromotionForm()
    return render(request, "inventory/promotion_form.html", {"form": form, "title": "New Promotion"})


@manager_required
def promotion_edit(request, pk):
    promotion = get_object_or_404(Promotion, pk=pk)
    if request.method == "POST":
        form = PromotionForm(request.POST, instance=promotion)
        if form.is_valid():
            form.save()
            messages.success(request, "Promotion updated.")
            return redirect("inventory:promotion_list")
    else:
        form = PromotionForm(instance=promotion)
    return render(request, "inventory/promotion_form.html", {"form": form, "title": f"Edit {promotion.title}"})


@manager_required
def promotion_delete(request, pk):
    promotion = get_object_or_404(Promotion, pk=pk)
    if request.method == "POST":
        promotion.delete()
        messages.success(request, "Promotion deleted.")
        return redirect("inventory:promotion_list")
    return render(request, "inventory/promotion_confirm_delete.html", {"promotion": promotion})
