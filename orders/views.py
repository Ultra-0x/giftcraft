from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from accounts.permissions import staff_required
from inventory.models import StockMovement
from sales.models import Sale, SaleItem
from .forms import DeliveryStatusForm
from .models import WhatsAppOrder, DeliveryRequest

# ---------- Staff: WhatsApp order management ----------

@staff_required
def whatsapp_order_list(request):
    orders = WhatsAppOrder.objects.all().prefetch_related("items")
    status = request.GET.get("status", "")
    if status:
        orders = orders.filter(status=status)
    return render(request, "orders/whatsapp_order_list.html", {"orders": orders, "status": status})


@staff_required
def whatsapp_order_detail(request, pk):
    order = get_object_or_404(WhatsAppOrder, pk=pk)
    return render(request, "orders/whatsapp_order_detail.html", {"order": order, "wa_link": order.whatsapp_link()})


@staff_required
def whatsapp_order_set_status(request, pk, status):
    order = get_object_or_404(WhatsAppOrder, pk=pk)
    valid_statuses = dict(WhatsAppOrder.STATUS_CHOICES)
    if status in valid_statuses:
        order.status = status
        order.save(update_fields=["status"])
        messages.success(request, f"Order marked as {valid_statuses[status]}.")
    return redirect("orders:whatsapp_order_detail", pk=pk)


@staff_required
def whatsapp_order_convert_to_sale(request, pk):
    order = get_object_or_404(WhatsAppOrder, pk=pk)
    if order.resulting_sales.exists():
        messages.warning(request, "This order was already converted to a sale.")
        return redirect("orders:whatsapp_order_detail", pk=pk)

    for item in order.items.all():
        if item.quantity > item.product.stock_quantity:
            messages.error(request, f"Not enough stock for {item.product.name}.")
            return redirect("orders:whatsapp_order_detail", pk=pk)

    sale = Sale.objects.create(
        cashier=request.user, customer=order.customer, payment_method=Sale.PAYMENT_CASH,
        source=Sale.SOURCE_WHATSAPP, whatsapp_order=order,
    )
    for item in order.items.all():
        SaleItem.objects.create(
            sale=sale, product=item.product, quantity=item.quantity,
            unit_price=item.unit_price, unit_cost=item.product.cost_price,
        )
        item.product.stock_quantity -= item.quantity
        item.product.save(update_fields=["stock_quantity"])
        StockMovement.objects.create(
            product=item.product, quantity_change=-item.quantity, reason=StockMovement.REASON_SALE,
            note=f"WhatsApp order #{order.id} -> Sale #{sale.id}", created_by=request.user,
        )
    order.status = WhatsAppOrder.STATUS_CONFIRMED
    order.save(update_fields=["status"])
    messages.success(request, f"Converted to Sale #{sale.id}.")
    return redirect("sales:sale_detail", pk=sale.id)


# ---------- Staff: Delivery management ----------

@staff_required
def delivery_list(request):
    deliveries = DeliveryRequest.objects.select_related("assigned_rider", "whatsapp_order")
    status = request.GET.get("status", "")
    if status:
        deliveries = deliveries.filter(status=status)
    return render(request, "orders/delivery_list.html", {"deliveries": deliveries, "status": status})


@staff_required
def delivery_update(request, pk):
    delivery = get_object_or_404(DeliveryRequest, pk=pk)
    if request.method == "POST":
        form = DeliveryStatusForm(request.POST, instance=delivery)
        if form.is_valid():
            form.save()
            messages.success(request, "Delivery updated.")
            return redirect("orders:delivery_list")
    else:
        form = DeliveryStatusForm(instance=delivery)
    return render(request, "orders/delivery_form.html", {"form": form, "delivery": delivery})
