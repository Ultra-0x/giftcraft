from django.urls import path
from . import views

app_name = "orders"

urlpatterns = [
    # Staff: WhatsApp orders
    path("whatsapp-orders/", views.whatsapp_order_list, name="whatsapp_order_list"),
    path("whatsapp-orders/<int:pk>/", views.whatsapp_order_detail, name="whatsapp_order_detail"),
    path("whatsapp-orders/<int:pk>/status/<str:status>/", views.whatsapp_order_set_status, name="whatsapp_order_set_status"),
    path("whatsapp-orders/<int:pk>/convert/", views.whatsapp_order_convert_to_sale, name="whatsapp_order_convert"),

    # Staff: deliveries
    path("deliveries/", views.delivery_list, name="delivery_list"),
    path("deliveries/<int:pk>/edit/", views.delivery_update, name="delivery_update"),
]
