from django.urls import path
from . import views
from .views import register_view, logout_view
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.home, name='home'),
    path('home/', views.home, name='home'),
    path("collections/", views.collections, name="collections"),
    path('register/', views.register_view, name='register'),
    path("login/", auth_views.LoginView.as_view(template_name="Registration/login.html"), name="login"),
    path('logout/', views.logout_view, name='logout'), 
    path('logout-success/', views.logout_success, name='logout_success'),
    path('contact/', views.contact, name='contact'),
    path('cart/', views.cart_view, name='cart'),
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('customer/', views.customer_page, name='customer-page'),
    path('checkout/', views.checkout, name='checkout'),              
    # path('place-order/', views.place_order, name='place_order'),
    
    path('pay-now/', views.pay_now, name='pay_now'),
    path('order/success/', views.order_success, name='order_success'),

    path('product/<int:product_id>/', views.product_detail, name='product_detail'),
    path('buy/', views.buy_view, name='buy'),
    path('receipt/<int:order_id>/', views.order_receipt, name='order_receipt'),
    path('products/', views.product_list, name='product_list'),
    path('download-invoice/<int:order_id>/', views.generate_invoice_pdf, name='download_invoice'),
    path('test-email/', views.test_email, name='test_email'),
    path('pay/', views.initiate_payment, name='initiate_payment'),
    path('razorpay/', views.razorpay_payment, name='razorpay_payment'),
    
    path('payment-handler/', views.payment_handler, name='payment_handler'),
    path('phonepe-payment/', views.phonepe_payment, name='phonepe_payment'),
    path('gpay-payment/', views.gpay_payment, name='gpay_payment'),
    path('paytm-payment/', views.paytm_payment, name='paytm_payment'),
    path("payment/", views.payment_page, name="payment_page"),
    path('payment-success/', views.payment_success, name='payment_success'),
    path('razorpay/', views.razorpay_payment, name='razorpay_payment'),

]
