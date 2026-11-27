from django.urls import path
from inventory import views as inventory_views

app_name = "storefront"

urlpatterns = [
    path("", inventory_views.storefront_home, name="home"),
    path("catalog/", inventory_views.storefront_catalog, name="catalog"),
    path("business-gifting/", inventory_views.storefront_business_gifting, name="business_gifting"),
    path("how-it-works/", inventory_views.storefront_how_it_works, name="how_it_works"),
    path("contact/", inventory_views.storefront_contact, name="contact"),
    path("contact-request/", inventory_views.storefront_contact_request, name="contact_request"),
]
