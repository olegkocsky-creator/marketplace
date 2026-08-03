from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('product/<int:pk>/', views.product_detail, name='product_detail'),
    path('register/', views.register_view, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='shop/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('profile/', views.profile, name='profile'),
    path('favorites/', views.favorites, name='favorites'),
    path('favorite/<int:pk>/toggle/', views.toggle_favorite, name='toggle_favorite'),
    path('cart/', views.cart, name='cart'),
    path('cart/add/<int:pk>/', views.add_to_cart, name='add_to_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('order/<int:pk>/', views.order_detail, name='order_detail'),
    # AJAX
    path('api/cart/add/<int:pk>/', views.ajax_add_to_cart, name='ajax_add_to_cart'),
    path('api/favorite/<int:pk>/', views.ajax_toggle_favorite, name='ajax_toggle_favorite'),
    path('api/product/<int:pk>/', views.ajax_quick_view, name='ajax_quick_view'),
]
