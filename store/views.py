
import json
import uuid
import base64
from decimal import Decimal
from pathlib import Path

from django.core.files.base import ContentFile
from django.db import transaction
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Product, ProductVariant, Order, OrderItem, CustomerProfile
from .ai import ask_ai, describe_uploaded_image, find_products, product_payload


CATEGORY_ITEMS = [
    {"slug": "hoodies", "name": "Hoodies"},
    {"slug": "shoes", "name": "Shoes"},
    {"slug": "socks", "name": "Socks"},
    {"slug": "belts", "name": "Belts"},
    {"slug": "pants", "name": "Pants"},
    {"slug": "t-shirts", "name": "T-Shirts"},
    {"slug": "boxers", "name": "Boxers"},
    {"slug": "sweaters", "name": "Sweaters"},
    {"slug": "jackets", "name": "Jackets"},
]


# =========================
# SIGNUP
# =========================

def signup(request):
    if request.user.is_authenticated:
        return redirect("shop")

    if request.method == "POST":
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            CustomerProfile.objects.get_or_create(user=user)
            login(request, user)

            messages.success(
                request,
                "तपाईंको Account सफलतापूर्वक बन्यो। स्वागत छ!"
            )

            return redirect(request.GET.get("next") or "shop")
    else:
        form = UserCreationForm()

    return render(
        request,
        "registration/signup.html",
        {"form": form}
    )


# =========================
# HOME
# =========================

def home(request):
    products = Product.objects.filter(
        is_available=True,
        is_featured=True
    )[:8]

    return render(request, "store/home.html", {
        "products": products,
        "categories": CATEGORY_ITEMS
    })


# =========================
# SHOP
# =========================

def shop(request, category_slug=None):
    products = Product.objects.filter(is_available=True)
    selected_category = None

    if category_slug:
        selected_category = next(
            (
                item for item in CATEGORY_ITEMS
                if item["slug"] == category_slug
            ),
            None
        )

        if selected_category:
            products = products.filter(category=category_slug)
        else:
            products = products.none()

    return render(request, "store/shop.html", {
        "products": products,
        "categories": CATEGORY_ITEMS,
        "selected_category": selected_category,
    })


# =========================
# PRODUCT DETAIL
# =========================

def product_detail(request, slug):
    product = get_object_or_404(
        Product,
        slug=slug,
        is_available=True
    )

    variants = product.variants.filter(stock__gt=0)

    sizes = list(
        variants.values_list("size", flat=True).distinct()
    )

    colors = list(
        variants.values_list("color", flat=True).distinct()
    )

    return render(request, "store/product_detail.html", {
        "product": product,
        "variants": variants,
        "sizes": sizes,
        "colors": colors,
    })


# =========================
# ADD TO CART
# Login आवश्यक छैन
# =========================

@require_POST
def add_to_cart(request, slug):
    product = get_object_or_404(
        Product,
        slug=slug,
        is_available=True
    )

    size = request.POST.get("size", "")
    color = request.POST.get("color", "")

    try:
        quantity = max(
            1,
            int(request.POST.get("quantity", "1"))
        )
    except (TypeError, ValueError):
        quantity = 1

    variant = ProductVariant.objects.filter(
        product=product,
        size=size,
        color=color
    ).first()

    if variant is None:
        messages.error(
            request,
            "यो Size र Color उपलब्ध छैन। कृपया अर्को छान्नुहोस्।"
        )
        return redirect("product_detail", slug=slug)

    if variant.stock < quantity:
        messages.error(
            request,
            f"उपलब्ध Stock {variant.stock} मात्र छ।"
        )
        return redirect("product_detail", slug=slug)

    cart = request.session.get("cart", {})
    key = str(variant.pk)

    try:
        current_quantity = int(cart.get(key, 0))
    except (TypeError, ValueError):
        current_quantity = 0

    new_quantity = current_quantity + quantity

    if new_quantity > variant.stock:
        messages.error(
            request,
            f"यो विकल्पको जम्मा Stock {variant.stock} मात्र छ।"
        )
        return redirect("product_detail", slug=slug)

    cart[key] = new_quantity

    request.session["cart"] = cart
    request.session.modified = True

    messages.success(request, "सामान Cart मा थपियो।")

    return redirect("cart")


# =========================
# CART
# =========================

def cart_view(request):
    cart = request.session.get("cart", {})

    rows = []
    total = Decimal("0.00")
    valid_cart = {}

    for variant_id, quantity in cart.items():
        try:
            variant = ProductVariant.objects.select_related(
                "product"
            ).get(pk=int(variant_id))

            quantity = max(1, int(quantity))

            if variant.stock <= 0:
                continue

            if not variant.product.is_available:
                continue

            quantity = min(quantity, variant.stock)

            subtotal = variant.product.price * quantity

            rows.append({
                "variant": variant,
                "quantity": quantity,
                "subtotal": subtotal
            })

            total += subtotal
            valid_cart[str(variant_id)] = quantity

        except (
            ProductVariant.DoesNotExist,
            ValueError,
            TypeError
        ):
            continue

    if valid_cart != cart:
        request.session["cart"] = valid_cart
        request.session.modified = True

    return render(request, "store/cart.html", {
        "rows": rows,
        "total": total
    })


# =========================
# UPDATE CART
# =========================

@require_POST
def update_cart(request, variant_id):
    cart = request.session.get("cart", {})
    key = str(variant_id)

    if key not in cart:
        return redirect("cart")

    try:
        quantity = int(request.POST.get("quantity", "1"))

        variant = ProductVariant.objects.get(pk=variant_id)

        if quantity <= 0:
            cart.pop(key, None)

        elif quantity <= variant.stock:
            cart[key] = quantity

        else:
            messages.error(
                request,
                f"उपलब्ध Stock {variant.stock} मात्र छ।"
            )

    except (
        ValueError,
        TypeError,
        ProductVariant.DoesNotExist
    ):
        cart.pop(key, None)

    request.session["cart"] = cart
    request.session.modified = True

    return redirect("cart")


# =========================
# REMOVE CART
# =========================

@require_POST
def remove_from_cart(request, variant_id):
    cart = request.session.get("cart", {})

    cart.pop(str(variant_id), None)

    request.session["cart"] = cart
    request.session.modified = True

    return redirect("cart")


# =========================
# AI CHAT
# =========================

@require_POST
def ai_chat(request):
    try:
        data = json.loads(request.body.decode("utf-8"))

        message = str(
            data.get("message", "")
        ).strip()[:1200]

        language = data.get("language", "both")
        budget = data.get("budget")

        if not message:
            return JsonResponse({
                "error": "कृपया message लेख्नुहोस्।"
            }, status=400)

        history = request.session.get(
            "solties_ai_history",
            []
        )

        answer, products = ask_ai(
            message,
            language=language,
            budget=budget,
            history=history
        )

        history.extend([
            {
                "role": "user",
                "content": message
            },
            {
                "role": "assistant",
                "content": answer
            }
        ])

        request.session["solties_ai_history"] = history[-24:]
        request.session.modified = True

        return JsonResponse({
            "answer": answer,
            "products": products
        })

    except Exception as exc:
        return JsonResponse({
            "error": "AI अहिले उपलब्ध छैन। कृपया फेरि प्रयास गर्नुहोस्।",
            "detail": str(exc)[:250]
        }, status=503)


# =========================
# AI IMAGE SEARCH
# =========================

@require_POST
def ai_image_search(request):
    photo = request.FILES.get("photo")

    if not photo:
        return JsonResponse({
            "error": "पहिले कपडाको फोटो छान्नुहोस्।"
        }, status=400)

    try:
        description = describe_uploaded_image(photo)

        products = find_products(
            description,
            limit=8
        )

        return JsonResponse({
            "description": description,
            "products": product_payload(products),
            "message": (
                "फोटोको आधारमा मिल्दोजुल्दो सामान खोजियो।"
                if products
                else "फोटो बुझियो, तर मिल्दो सामान भेटिएन।"
            )
        })

    except (RuntimeError, ValueError) as exc:
        return JsonResponse({
            "error": str(exc)
        }, status=400)

    except Exception as exc:
        return JsonResponse({
            "error": "Photo search अहिले असफल भयो।",
            "detail": str(exc)[:250]
        }, status=503)


# =========================
# GET CART ROWS
# =========================

def _cart_rows(request, selected_ids=None):
    cart = request.session.get("cart", {})

    selected = (
        {str(x) for x in selected_ids}
        if selected_ids is not None
        else None
    )

    rows = []
    total = Decimal("0.00")
    cleaned = {}

    for variant_id, raw_quantity in cart.items():
        if selected is not None:
            if str(variant_id) not in selected:
                continue

        try:
            variant = ProductVariant.objects.select_related(
                "product"
            ).get(pk=int(variant_id))

            quantity = int(raw_quantity)

            if quantity < 1:
                continue

            if variant.stock < 1:
                continue

            if not variant.product.is_available:
                continue

            quantity = min(quantity, variant.stock)

            subtotal = variant.product.price * quantity

            rows.append({
                "variant": variant,
                "quantity": quantity,
                "subtotal": subtotal
            })

            total += subtotal
            cleaned[str(variant_id)] = quantity

        except (
            ProductVariant.DoesNotExist,
            ValueError,
            TypeError
        ):
            continue

    if selected is None and cleaned != cart:
        request.session["cart"] = cleaned
        request.session.modified = True

    return rows, total


# =========================
# CREATE ORDER
# Product photo पनि सुरक्षित गर्ने
# =========================

def _create_order_from_rows(rows, total, details, payment_method, user):
    order = Order.objects.create(
        customer_name=details["name"],
        phone=details["phone"],
        email=details["email"],
        address=details["address"],
        city=details["city"],
        payment_method=payment_method,
        status="pending",
        total=total,
        payment_status=(
            "pending" if payment_method != "cod" else "unpaid"
        ),
        user=user,
    )

    for row in rows:
        variant = row["variant"]
        product = variant.product

        order_item = OrderItem.objects.create(
            order=order,
            product_name=product.name,
            size=variant.size,
            color=variant.color,
            unit_price=product.price,
            quantity=row["quantity"],
            variant=variant
        )

        # Product को फोटो OrderItem मा सुरक्षित गर्ने
        if product.image:
            try:
                product.image.open("rb")
                image_content = product.image.read()

                extension = Path(
                    product.image.name
                ).suffix or ".jpg"

                filename = (
                    f"order_{order.pk}_"
                    f"item_{order_item.pk}{extension}"
                )

                order_item.product_image.save(
                    filename,
                    ContentFile(image_content),
                    save=True
                )

            except (OSError, ValueError):
                pass

            finally:
                try:
                    product.image.close()
                except Exception:
                    pass

    return order


# =========================
# MARK ORDER PAID
# =========================

def _mark_order_paid(order, transaction_id):
    """
    Verified payment लाई paid बनाउने।
    Stock एक पटक मात्र घटाउने।
    """

    with transaction.atomic():
        locked_order = Order.objects.select_for_update().get(
            pk=order.pk
        )

        if locked_order.payment_status == "paid":
            return locked_order

        items = list(locked_order.items.all())
        locked_variants = []

        for item in items:
            variant = item.variant

            if variant is not None:
                variant = ProductVariant.objects.select_for_update().select_related(
                    "product"
                ).filter(pk=variant.pk).first()

            else:
                variant = ProductVariant.objects.select_for_update().select_related(
                    "product"
                ).filter(
                    product__name=item.product_name,
                    size=item.size,
                    color=item.color
                ).first()

            if variant is None:
                raise ValueError(
                    f"{item.product_name} को Product Variant भेटिएन।"
                )

            if variant.stock < item.quantity:
                raise ValueError(
                    f"{item.product_name} को Stock पर्याप्त छैन।"
                )

            locked_variants.append((variant, item.quantity))

        for variant, quantity in locked_variants:
            variant.stock -= quantity
            variant.save(update_fields=["stock"])

        locked_order.payment_status = "paid"
        locked_order.gateway_transaction_id = str(
            transaction_id
        )[:120]

        locked_order.status = "confirmed"
        locked_order.stock_deducted = True

        locked_order.save(update_fields=[
            "payment_status",
            "gateway_transaction_id",
            "status",
            "stock_deducted"
        ])

        return locked_order


# =========================
# CHECKOUT
# Login आवश्यक छैन
# =========================

def checkout(request):
    cart = request.session.get("cart", {})

    # Cart बाट छानिएका सामानहरू प्राप्त गर्ने
    if (
        request.method == "POST"
        and not request.POST.get("customer_name")
    ):
        selected_ids = [
            str(x)
            for x in request.POST.getlist("selected_items")
            if str(x) in cart
        ]

        if not selected_ids:
            messages.error(
                request,
                "Checkout गर्न कम्तीमा एउटा सामान छान्नुहोस्।"
            )
            return redirect("cart")

        for variant_id in selected_ids:
            try:
                quantity = int(
                    request.POST.get(
                        f"quantity_{variant_id}",
                        cart[variant_id]
                    )
                )

                variant = ProductVariant.objects.get(
                    pk=int(variant_id)
                )

                if quantity < 1 or quantity > variant.stock:
                    raise ValueError

                cart[variant_id] = quantity

            except (
                ValueError,
                TypeError,
                ProductVariant.DoesNotExist
            ):
                messages.error(
                    request,
                    "सामानको Quantity वा Stock मिलेन।"
                )
                return redirect("cart")

        request.session["cart"] = cart
        request.session["selected_cart_items"] = selected_ids
        request.session.modified = True

        return redirect("checkout")

    selected_ids = (
        request.session.get("selected_cart_items")
        or list(cart.keys())
    )

    rows, total = _cart_rows(request, selected_ids)

    if not rows:
        messages.error(
            request,
            "तपाईंको Cart खाली छ वा छानिएका सामानको Stock उपलब्ध छैन।"
        )
        return redirect("cart")

    from .payments import (
        PaymentGatewayError,
        esewa_configured,
        esewa_form_data,
        khalti_configured,
        initiate_khalti,
    )

    if request.method == "POST":
        details = {
            "name": request.POST.get(
                "customer_name", ""
            ).strip()[:160],

            "phone": request.POST.get(
                "phone", ""
            ).strip()[:30],

            "email": request.POST.get(
                "email", ""
            ).strip()[:254],

            "address": request.POST.get(
                "address", ""
            ).strip(),

            "city": request.POST.get(
                "city", ""
            ).strip()[:100],
        }

        payment = request.POST.get(
            "payment_method",
            "cod"
        )

        allowed = {
            "cod",
            "esewa",
            "khalti"
        }

        if not all([
            details["name"],
            details["phone"],
            details["address"],
            details["city"]
        ]):
            messages.error(
                request,
                "नाम, फोन, ठेगाना र शहर अनिवार्य छन्।"
            )

        elif payment not in allowed:
            messages.error(
                request,
                "छानिएको Payment Method उपलब्ध छैन।"
            )

        elif payment == "esewa" and not esewa_configured():
            messages.error(
                request,
                "eSewa Merchant credentials सेट गरिएको छैन।"
            )

        elif payment == "khalti" and not khalti_configured():
            messages.error(
                request,
                "Khalti Merchant Secret Key सेट गरिएको छैन।"
            )

        else:
            try:
                with transaction.atomic():
                    fresh_rows = []
                    fresh_total = Decimal("0.00")

                    for row in rows:
                        variant = ProductVariant.objects.select_for_update().select_related(
                            "product"
                        ).get(pk=row["variant"].pk)

                        quantity = row["quantity"]

                        if (
                            not variant.product.is_available
                            or variant.stock < quantity
                        ):
                            raise ValueError(
                                f"{variant.product.name} को Stock पर्याप्त छैन।"
                            )

                        subtotal = variant.product.price * quantity

                        fresh_rows.append({
                            "variant": variant,
                            "quantity": quantity,
                            "subtotal": subtotal
                        })

                        fresh_total += subtotal

                    order = _create_order_from_rows(
                        fresh_rows,
                        fresh_total,
                        details,
                        payment,
                        request.user if request.user.is_authenticated else None
                    )

                    # Login भएको ग्राहकको स्थायी Contact Profile अपडेट गर्ने
                    if request.user.is_authenticated:
                        CustomerProfile.objects.update_or_create(
                            user=request.user,
                            defaults={
                                "phone": details["phone"],
                                "address": details["address"],
                                "city": details["city"],
                            }
                        )

                    # Cash on Delivery
                    if payment == "cod":
                        for row in fresh_rows:
                            variant = row["variant"]
                            variant.stock -= row["quantity"]
                            variant.save(update_fields=["stock"])

                        order.status = "confirmed"
                        order.stock_deducted = True

                        order.save(update_fields=[
                            "status",
                            "stock_deducted"
                        ])

                    # eSewa reference
                    elif payment == "esewa":
                        order.payment_reference = (
                            f"SW-{order.pk}-{uuid.uuid4().hex[:12]}"
                        )

                        order.save(
                            update_fields=["payment_reference"]
                        )

            except (
                ValueError,
                ProductVariant.DoesNotExist
            ) as exc:
                messages.error(
                    request,
                    str(exc) or "Stock जाँच गर्दा समस्या आयो।"
                )
                return redirect("cart")

            # COD Order सफल
            if payment == "cod":
                for variant_id in selected_ids:
                    cart.pop(str(variant_id), None)

                request.session["cart"] = cart

                request.session.pop(
                    "selected_cart_items",
                    None
                )

                request.session["last_order_id"] = order.pk
                request.session.modified = True

                return redirect(
                    "order_success",
                    order_id=order.pk
                )

            # Online Payment
            try:
                if payment == "esewa":
                    form_data = esewa_form_data(
                        order,
                        request
                    )

                    return render(
                        request,
                        "store/esewa_redirect.html",
                        {"payment": form_data}
                    )

                if payment == "khalti":
                    pidx, payment_url = initiate_khalti(
                        order,
                        request
                    )

                    order.payment_reference = pidx

                    order.save(
                        update_fields=["payment_reference"]
                    )

                    return redirect(payment_url)

            except PaymentGatewayError as exc:
                order.payment_status = "failed"

                order.save(
                    update_fields=["payment_status"]
                )

                messages.error(request, str(exc))
                return redirect("checkout")

    return render(request, "store/checkout.html", {
        "rows": rows,
        "total": total,
        "esewa_enabled": esewa_configured(),
        "khalti_enabled": khalti_configured(),
        "fonepay_enabled": False,
    })


# =========================
# ESEWA SUCCESS
# =========================

def esewa_success(request):
    from .payments import (
        PaymentGatewayError,
        verify_esewa_response
    )

    encoded = request.GET.get(
        "data", ""
    ).replace(" ", "+")

    try:
        payload = json.loads(
            base64.b64decode(
                encoded,
                validate=True
            ).decode("utf-8")
        )

        reference = payload.get(
            "transaction_uuid",
            ""
        )

        order = Order.objects.get(
            payment_reference=reference,
            payment_method="esewa"
        )

        transaction_id = verify_esewa_response(
            encoded,
            order
        )

        _mark_order_paid(order, transaction_id)

        request.session["last_order_id"] = order.pk

        cart = request.session.get("cart", {})

        for item in order.items.all():
            variant = item.variant

            if variant is None:
                variant = ProductVariant.objects.filter(
                    product__name=item.product_name,
                    size=item.size,
                    color=item.color
                ).first()

            if variant:
                cart.pop(str(variant.pk), None)

        request.session["cart"] = cart

        request.session.pop(
            "selected_cart_items",
            None
        )

        request.session.modified = True

        return redirect(
            "order_success",
            order_id=order.pk
        )

    except (
        ValueError,
        KeyError,
        TypeError,
        json.JSONDecodeError,
        PaymentGatewayError,
        Order.DoesNotExist
    ) as exc:
        messages.error(
            request,
            f"eSewa payment verify हुन सकेन: {str(exc)}"
        )
        return redirect("cart")


# =========================
# ESEWA FAILURE
# =========================

def esewa_failure(request):
    messages.error(
        request,
        "eSewa payment पूरा भएन। Order confirm गरिएको छैन।"
    )

    return redirect("cart")


# =========================
# KHALTI RETURN
# =========================

def khalti_return(request):
    from .payments import (
        PaymentGatewayError,
        verify_khalti
    )

    pidx = request.GET.get("pidx", "")

    order_id = request.GET.get(
        "purchase_order_id",
        ""
    )

    try:
        order = Order.objects.get(
            pk=int(order_id),
            payment_method="khalti",
            payment_reference=pidx
        )

        transaction_id = verify_khalti(
            pidx,
            order
        )

        _mark_order_paid(order, transaction_id)

        request.session["last_order_id"] = order.pk

        cart = request.session.get("cart", {})

        for item in order.items.all():
            variant = item.variant

            if variant is None:
                variant = ProductVariant.objects.filter(
                    product__name=item.product_name,
                    size=item.size,
                    color=item.color
                ).first()

            if variant:
                cart.pop(str(variant.pk), None)

        request.session["cart"] = cart

        request.session.pop(
            "selected_cart_items",
            None
        )

        request.session.modified = True

        return redirect(
            "order_success",
            order_id=order.pk
        )

    except (
        ValueError,
        TypeError,
        Order.DoesNotExist,
        PaymentGatewayError
    ) as exc:
        messages.error(
            request,
            f"Khalti payment verify हुन सकेन: {str(exc)}"
        )

        return redirect("cart")


# =========================
# ORDER SUCCESS
# Guest ले पनि आफ्नो Order हेर्न मिल्ने
# =========================

def order_success(request, order_id):
    order = get_object_or_404(
        Order,
        pk=order_id
    )

    if request.session.get("last_order_id") != order.pk:
        messages.error(
            request,
            "यो Order तपाईंको Session मा उपलब्ध छैन।"
        )
        return redirect("shop")

    return render(
        request,
        "store/order_success.html",
        {"order": order}
    )


# =========================
# MY ORDERS
# Login भएको User का Orders मात्र
# =========================

@login_required(login_url="login")
def my_orders(request):
    orders = Order.objects.filter(
        user=request.user
    ).prefetch_related(
        "items"
    ).order_by("-created_at")

    return render(request, "store/my_orders.html", {
        "orders": orders
    })
