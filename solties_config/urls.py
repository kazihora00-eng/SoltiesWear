from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from store import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/signup/", views.signup, name="signup"),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", views.home, name="home"),
    path("shop/", views.shop, name="shop"),
    path("shop/category/<slug:category_slug>/", views.shop, name="shop_category"),
    path("product/<slug:slug>/", views.product_detail, name="product_detail"),
    path("cart/", views.cart_view, name="cart"),
    path("checkout/", views.checkout, name="checkout"),
    path("payments/esewa/success/", views.esewa_success, name="esewa_success"),
    path("payments/esewa/failure/", views.esewa_failure, name="esewa_failure"),
    path("payments/khalti/return/", views.khalti_return, name="khalti_return"),
    path("order/<int:order_id>/success/", views.order_success, name="order_success"),
    path("cart/add/<slug:slug>/", views.add_to_cart, name="add_to_cart"),
    path("cart/update/<int:variant_id>/", views.update_cart, name="update_cart"),
    path("cart/remove/<int:variant_id>/", views.remove_from_cart, name="remove_from_cart"),
    path("ai/chat/", views.ai_chat, name="ai_chat"),
    path("ai/image-search/", views.ai_image_search, name="ai_image_search"),
    path("my-orders/", views.my_orders, name="my_orders"),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
