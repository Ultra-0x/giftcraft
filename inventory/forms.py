from django import forms
from .models import Product, Category, Supplier, Promotion


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "name", "sku", "category", "supplier", "description", "image",
            "cost_price", "selling_price", "stock_quantity", "low_stock_threshold",
            "expiry_date", "is_active",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "expiry_date": forms.DateInput(attrs={"type": "date"}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "description"]


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ["name", "phone_number", "email", "address"]


class PromotionForm(forms.ModelForm):
    class Meta:
        model = Promotion
        fields = ["title", "banner_text", "products", "discount_percent", "start_date", "end_date", "is_active"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
            "products": forms.CheckboxSelectMultiple,
        }


class RestockForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, label="Quantity to add")
    note = forms.CharField(required=False, max_length=255)


class ContactRequestForm(forms.Form):
    REQUEST_TYPE_CHOICES = [
        ("birthday", "Birthday surprise"),
        ("wedding", "Wedding or bridal celebration"),
        ("anniversary", "Anniversary"),
        ("proposal", "Proposal"),
        ("holiday", "Holiday / seasonal gifting"),
        ("milestone", "Graduation or milestone"),
        ("baby_shower", "Baby shower / new arrival"),
        ("care", "Get well / just because"),
        ("corporate", "Corporate gifting"),
        ("other", "Something else"),
    ]

    name = forms.CharField(
        max_length=150,
        label="Your name",
        widget=forms.TextInput(attrs={"autocomplete": "name"}),
    )
    phone = forms.CharField(
        max_length=20,
        label="Your phone / WhatsApp number",
        widget=forms.TelInput(attrs={"autocomplete": "tel"}),
    )
    request_type = forms.ChoiceField(
        label="What are you planning?",
        choices=REQUEST_TYPE_CHOICES,
    )
    recipient_name = forms.CharField(
        required=False,
        max_length=150,
        label="Who are you surprising? (optional)",
    )
    preferred_date = forms.DateField(
        required=False,
        label="Preferred delivery date (optional)",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    delivery_area = forms.CharField(
        required=False,
        max_length=255,
        label="Delivery area (optional)",
    )
    budget = forms.CharField(
        required=False,
        max_length=100,
        label="Approximate budget (optional)",
        help_text="A range is fine; it helps us suggest options that fit.",
        widget=forms.TextInput(attrs={"placeholder": "e.g. ₦30,000–₦50,000"}),
    )
    message = forms.CharField(
        max_length=1500,
        label="Message",
        help_text="Share any gift ideas, preferences or details you’d like us to know.",
        widget=forms.Textarea(attrs={"rows": 4}),
    )
