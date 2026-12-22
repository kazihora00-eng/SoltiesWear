from django.db import models
from django.conf import settings


# ==========================================
# PRODUCT MODEL
# ==========================================

class Product(models.Model):

    CATEGORY_CHOICES = [
        ("hoodies", "Hoodies"),
        ("shoes", "Shoes"),
        ("socks", "Socks"),
        ("belts", "Belts"),
        ("pants", "Pants"),
        ("t-shirts", "T-Shirts"),
        ("boxers", "Boxers"),
        ("sweaters", "Sweaters"),
        ("jackets", "Jackets"),
        ("Unisex", "Unisex / Other"),
    ]

    name = models.CharField(max_length=160)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    image = models.ImageField(
        upload_to="products/",
        blank=True,
        null=True
    )

    category = models.CharField(
        max_length=80,
        choices=CATEGORY_CHOICES,
        default="t-shirts"
    )

    sizes = models.CharField(
        max_length=80,
        default="S, M, L, XL"
    )

    tags = models.CharField(
        max_length=250,
        blank=True,
        help_text="AI search keywords"
    )

    is_featured = models.BooleanField(default=False)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


# ==========================================
# PRODUCT VARIANT MODEL
# ==========================================

class ProductVariant(models.Model):

    SIZE_CHOICES = [
        ("XS", "XS"),
        ("S", "S"),
        ("M", "M"),
        ("L", "L"),
        ("XL", "XL"),
        ("XXL", "XXL"),
        ("XXXL", "XXXL"),
        ("Free Size", "Free Size"),
    ]

    COLOR_CHOICES = [
        ("Black", "Black"),
        ("White", "White"),
        ("Red", "Red"),
        ("Blue", "Blue"),
        ("Navy", "Navy"),
        ("Grey", "Grey"),
        ("Green", "Green"),
        ("Brown", "Brown"),
        ("Beige", "Beige"),
        ("Pink", "Pink"),
        ("Yellow", "Yellow"),
        ("Other", "Other"),
    ]

    product = models.ForeignKey(
        Product,
        related_name="variants",
        on_delete=models.CASCADE
    )

    size = models.CharField(
        max_length=20,
        choices=SIZE_CHOICES
    )

    color = models.CharField(
        max_length=30,
        choices=COLOR_CHOICES
    )

    stock = models.PositiveIntegerField(
        default=0,
        help_text="Available stock quantity"
    )

    sku = models.CharField(
        max_length=64,
        blank=True
    )

    class Meta:
        ordering = ["size", "color"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "size", "color"],
                name="unique_product_size_color"
            )
        ]

    def __str__(self):
        return (
            f"{self.product.name} — "
            f"{self.size} / {self.color} "
            f"({self.stock} stock)"
        )


# ==========================================
# CUSTOMER PROFILE MODEL
# ==========================================

class CustomerProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="customer_profile"
    )

    phone = models.CharField(
        max_length=30,
        blank=True
    )

    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Customer Profile - {self.user}"


# ==========================================
# ORDER MODEL
# ==========================================

class Order(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders"
    )

    PAYMENT_CHOICES = [
        ("cod", "Cash on Delivery"),
        ("esewa", "eSewa"),
        ("khalti", "Khalti"),
        ("fonepay", "Fonepay"),
    ]

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("confirmed", "Confirmed"),
        ("processing", "Processing"),
        ("shipped", "Shipped"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    PAYMENT_STATUS_CHOICES = [
        ("unpaid", "Unpaid"),
        ("pending", "Pending"),
        ("paid", "Paid"),
        ("failed", "Failed"),
        ("refunded", "Refunded"),
    ]

    customer_name = models.CharField(max_length=160)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    address = models.TextField()
    city = models.CharField(max_length=100)

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES,
        default="cod"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    total = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    created_at = models.DateTimeField(auto_now_add=True)
    payment_reference = models.CharField(max_length=120, blank=True)
    gateway_transaction_id = models.CharField(max_length=120, blank=True)

    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default="unpaid"
    )

    stock_deducted = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk} - {self.customer_name}"


# ==========================================
# ORDER ITEM MODEL
# ==========================================

class OrderItem(models.Model):

    order = models.ForeignKey(
        Order,
        related_name="items",
        on_delete=models.CASCADE
    )

    variant = models.ForeignKey(
        ProductVariant,
        related_name="order_items",
        null=True,
        blank=True,
        on_delete=models.SET_NULL
    )

    product_image = models.ImageField(
        upload_to="orders/products/",
        blank=True,
        null=True
    )

    product_name = models.CharField(max_length=160)
    size = models.CharField(max_length=20)
    color = models.CharField(max_length=30)

    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    quantity = models.PositiveIntegerField()

    @property
    def subtotal(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return (
            f"{self.product_name} "
            f"({self.size}/{self.color}) "
            f"x {self.quantity}"
        )
