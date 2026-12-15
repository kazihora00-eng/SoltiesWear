
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.http import urlencode

from .models import Product, ProductVariant, Order, OrderItem


# ---------------- PHOTO HELPER ----------------

def get_item_photo(item, width=65, height=65):
    if item.product_image:
        image_url = item.product_image.url
    elif item.variant and item.variant.product.image:
        image_url = item.variant.product.image.url
    else:
        return "No Photo"

    return format_html(
        '<img src="{}" width="{}" height="{}" '
        'style="object-fit:cover;border-radius:8px;" />',
        image_url,
        width,
        height,
    )


# ---------------- PRODUCT VARIANTS ----------------

class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1
    fields = ("size", "color", "stock", "sku")
    show_change_link = True


# ---------------- PRODUCT ADMIN ----------------

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "photo_preview",
        "name",
        "price",
        "category",
        "is_available",
        "is_featured",
    )

    list_display_links = ("photo_preview", "name")
    list_filter = ("category", "is_available", "is_featured")
    search_fields = ("name", "description", "tags", "slug")
    prepopulated_fields = {"slug": ("name",)}
    list_editable = ("is_available", "is_featured")
    inlines = [ProductVariantInline]
    list_per_page = 25

    @admin.display(description="Product Photo")
    def photo_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="65" height="65" '
                'style="object-fit:cover;border-radius:8px;" />',
                obj.image.url,
            )
        return "No Photo"


# ---------------- VARIANT ADMIN ----------------

@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ("product", "size", "color", "stock", "sku")
    list_filter = ("size", "color")
    search_fields = ("product__name", "sku")
    list_editable = ("stock", "sku")
    list_per_page = 30


# ---------------- ORDER ITEM INLINE ----------------

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    show_change_link = True

    fields = (
        "product_photo",
        "product_name",
        "size",
        "color",
        "unit_price",
        "quantity",
        "variant",
    )

    readonly_fields = ("product_photo",)

    @admin.display(description="Product Photo")
    def product_photo(self, obj):
        if obj and obj.pk:
            return get_item_photo(obj, 75, 75)
        return "No Photo"


# ---------------- ORDER ADMIN ----------------

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "order_photo",
        "id",
        "customer_name",
        "phone",
        "city",
        "total",
        "payment_method",
        "payment_status",
        "status",
        "created_at",
    )

    list_display_links = ("id", "customer_name")

    list_filter = (
        "status",
        "payment_method",
        "payment_status",
        "created_at",
    )

    search_fields = (
        "customer_name",
        "phone",
        "email",
        "city",
        "address",
        "payment_reference",
        "gateway_transaction_id",
    )

    list_editable = ("status",)
    inlines = [OrderItemInline]
    list_per_page = 25

    fieldsets = (
        ("Customer Information", {
            "fields": (
                "user",
                "customer_name",
                "phone",
                "email",
            )
        }),

        ("Delivery Address", {
            "fields": (
                "city",
                "address",
            )
        }),

        ("Payment Information", {
            "fields": (
                "payment_method",
                "payment_reference",
                "gateway_transaction_id",
                "payment_status",
                "total",
            )
        }),

        ("Order Status", {
            "fields": (
                "status",
                "stock_deducted",
            )
        }),

        ("Order Date", {
            "fields": ("created_at",)
        }),
    )

    readonly_fields = ("created_at",)

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related(
            "items",
            "items__variant",
            "items__variant__product",
        )

    @admin.display(description="Product Photo")
    def order_photo(self, obj):
        for item in obj.items.all():
            photo = get_item_photo(item, 65, 65)
            if photo != "No Photo":
                return photo
        return "No Photo"


# ---------------- ORDER ITEM ADMIN ----------------

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):

    list_display = (
        "product_photo",
        "order",
        "product_name",
        "size",
        "color",
        "unit_price",
        "quantity",
        "edit_button",
    )

    list_display_links = ("product_name",)

    list_editable = (
        "size",
        "color",
        "unit_price",
        "quantity",
    )

    readonly_fields = ("product_photo",)

    fields = (
        "order",
        "product_photo",
        "product_image",
        "product_name",
        "size",
        "color",
        "unit_price",
        "quantity",
        "variant",
    )

    search_fields = (
        "product_name",
        "order__customer_name",
        "order__phone",
    )

    list_filter = ("size", "color")
    list_per_page = 25

    @admin.display(description="Product Photo")
    def product_photo(self, obj):
        if obj and obj.pk:
            return get_item_photo(obj, 75, 75)
        return "No Photo"

    @admin.display(description="Edit")
    def edit_button(self, obj):
        url = reverse(
            "admin:store_orderitem_change",
            args=[obj.pk],
        )

        return format_html(
            '<a href="{}" style="background:#417690;'
            'color:white;padding:6px 12px;border-radius:5px;'
            'text-decoration:none;">Edit</a>',
            url,
        )
