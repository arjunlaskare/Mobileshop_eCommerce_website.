from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .forms import RegisterForm, LoginForm, OrderForm, ContactForm
from .models import MobileProduct, CartItem, Product, Order, ContactMessage
from django.core.mail import send_mail
from django.template.loader import get_template
from xhtml2pdf import pisa
from django.http import HttpResponse
from django.conf import settings
import qrcode
from io import BytesIO
import base64
from .models import Cart
import razorpay
from django.views.decorators.csrf import csrf_exempt
import urllib.parse
from .models import Payment
from django.http import HttpResponseBadRequest
from decimal import Decimal

# Home Page
def home(request):
    products = MobileProduct.objects.filter(is_available=True)
    return render(request, 'store/home.html', {'products': products})

# All Mobile Collections
def collections(request):
    category = MobileProduct.objects.all()
    return render(request, 'store/collections.html', {'category': category})

# Register View
def register_view(request):
    if request.method == 'POST':
        reg_form = RegisterForm(request.POST)
        if reg_form.is_valid():
            user = reg_form.save(commit=False)
            user.set_password(reg_form.cleaned_data['password'])
            user.save()
            login(request, user)
            messages.success(request, "Registration successful.")
            return redirect('home')
        messages.error(request, "Registration failed. Please correct the errors.")
    else:
        reg_form = RegisterForm()
    return render(request, 'store/register.html', {'form': reg_form})

# Login View
def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user:
                login(request, user)
                messages.success(request, f"Welcome, {user.username}!")
                return redirect('home')
            messages.error(request, "Invalid username or password.")
    else:
        form = LoginForm()
    return render(request, 'Registration/login.html', {'form': form})

# Logout View
def logout_view(request):
    if request.method == 'POST':
        logout(request)
        return redirect('login')
    return redirect('home')

# Cart View
@login_required(login_url='login')
def cart_view(request):
    cart_items = CartItem.objects.filter(user=request.user)
    cart_total = sum(item.get_total() for item in cart_items)

    if request.method == 'POST':
        item_id = (
            request.POST.get('increase') or
            request.POST.get('decrease') or
            request.POST.get('remove')
        )

        try:
            item = CartItem.objects.get(id=item_id, user=request.user)

            if 'increase' in request.POST:
                item.quantity += 1
                item.save()
            elif 'decrease' in request.POST and item.quantity > 1:
                item.quantity -= 1
                item.save()
            elif 'remove' in request.POST:
                item.delete()
        except CartItem.DoesNotExist:
            messages.error(request, "Item not found in your cart.")

        return redirect('cart')

    return render(request, 'store/cart.html', {'cart_items': cart_items, 'cart_total': cart_total})

# Add to Cart
@login_required
def add_to_cart(request, product_id):
    product = get_object_or_404(MobileProduct, id=product_id)
    cart_item, created = CartItem.objects.get_or_create(user=request.user, product=product)
    
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    return redirect('cart')

# Checkout View
@login_required
def checkout(request):
    cart_items = CartItem.objects.filter(user=request.user)
    total_price = sum(item.get_total() for item in cart_items)
    upi_link, qr_code = generate_upi_qr("yourupi@upi", "Customer", total_price)

    return render(request, 'store/checkout.html', {
        'cart_items': cart_items,
        'total_price': total_price,
        'upi_link': upi_link,
        'qr_code': qr_code,
        'payment_app': 'PhonePe',
    })
    
# def razorpay_payment(request):
#     user = request.user
#     cart_items = Cart.objects.filter(user=user)
#     total_amount = sum(item.product.selling_price * item.quantity for item in cart_items)

#     if not cart_items.exists():
#         return render(request, 'store/pay_now.html', {'error': 'Your cart is empty.'})

#     client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

#     DATA = {
#         "amount": int(total_amount * 100),  # Convert to paise
#         "currency": "INR",
#         "receipt": f"receipt_{user.id}",
#         "payment_capture": 1
#     }

#     order = client.order.create(data=DATA)

#     context = {
#         "order_id": order['id'],
#         "razorpay_key": settings.RAZORPAY_KEY_ID,
#         "amount": total_amount,
#         "cart_items": cart_items,
#         "user": user
#     }

#     return render(request, 'store/razorpay_checkout.html', context)


def pay_now(request):
    cart_items = Cart.objects.filter(user=request.user)
    total_amount = 0

    for item in cart_items:
        total_amount += item.product.selling_price * item.quantity

    context = {
        'razorpay_key_id': "rzp_test_1DP5mmOlF5G5ag",
        'message': 'Order placed successfully! Please pay now.',
        'total_amount': total_amount,
    }
    return render(request, 'store/pay_now.html', context)





def _generate_upi_link(upi_id, name, note, total_amount):
    return (
        f"upi://pay?pa={upi_id}"
        f"&pn={urllib.parse.quote(name)}"
        f"&mc=&tid=&tr="
        f"&tn={urllib.parse.quote(note)}"
        f"&am={total_amount}"
        f"&cu=INR"
    )


# -----------------------
# PHONEPE PAYMENT
# -----------------------
def phonepe_payment(request):
    upi_id = "8830120371@ibl"  # Replace with your PhonePe UPI ID
    payee_name = "Your Shop Name"
    amount = 100  # in INR
    currency = "INR"
    note = "Payment for Order"

    upi_url = f"upi://pay?pa={upi_id}&pn={urllib.parse.quote(payee_name)}&am={amount}&cu={currency}&tn={urllib.parse.quote(note)}"

    html = f"""
    <html>
    <body>
        <h2>Redirecting to PhonePe...</h2>
        <script>
            window.location.href = "{upi_url}";
        </script>
    </body>
    </html>
    """
    return HttpResponse(html)




def gpay_payment(request):
    # Your actual UPI ID linked with Google Pay
    upi_id = "8830120371@ibl"  
    payee_name = "Arjun Mobile Shop"  # Name that will show in GPay

    # Amount to be charged (you can make this dynamic from cart)
    amount = 1500  # ₹1500
    currency = "INR"
    note = "Payment for Order #1234"

    # Google Pay deep link intent
    gpay_url = (
        f"intent://upi/pay?pa={upi_id}&pn={payee_name}"
        f"&am={amount}&cu={currency}&tn={note}"
        "#Intent;scheme=upi;package=com.google.android.apps.nbu.paisa.user;end"
    )

    # Return HTML page that redirects to Google Pay
    return HttpResponse(f"""
        <html>
        <head>
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
        </head>
        <body>
            <h2>Redirecting to Google Pay...</h2>
            <script>
                window.location.href = "{gpay_url}";
            </script>
        </body>
        </html>
    """)




# -----------------------
# PAYTM PAYMENT
# -----------------------
def paytm_payment(request):
    upi_id = "8830120371@ibl"  # Replace with your Paytm UPI ID
    payee_name = "Your Shop Name"
    amount = 100  # in INR
    currency = "INR"
    note = "Payment for Order"

    upi_url = f"upi://pay?pa={upi_id}&pn={urllib.parse.quote(payee_name)}&am={amount}&cu={currency}&tn={urllib.parse.quote(note)}"

    html = f"""
    <html>
    <body>
        <h2>Redirecting to Paytm...</h2>
        <script>
            window.location.href = "{upi_url}";
        </script>
    </body>
    </html>
    """
    return HttpResponse(html)



# Initialize Razorpay client once
razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


def razorpay_payment(request):
    """
    Renders templates/store/razorpay_checkout.html
    Creates a Razorpay order and passes:
      - razorpay_key
      - order_id
      - amount (rupees, as Decimal)
      - total_amount (for your template line '₹{{ total_amount }}')
    """
    # 1) Get the payable amount (₹) from your cart/session/previous step.
    #    Replace this with your actual cart total logic.
    amount_rupees = request.session.get("checkout_total_rupees")
    if amount_rupees is None:
        amount_rupees = Decimal("1500.00")  # fallback for testing

    amount_paise = int(Decimal(amount_rupees) * 100)

    # 2) Create Razorpay Order
    order_data = {
        "amount": amount_paise,
        "currency": "INR",
        "payment_capture": 1,  # auto-capture
    }
    order = razorpay_client.order.create(order_data)

    # 3) Persist a Payment row
    Payment.objects.create(
        user=request.user if request.user.is_authenticated else None,
        order_id=order["id"],
        amount_rupees=amount_rupees,
        amount_paise=amount_paise,
        status="Created",
        customer_name=getattr(request.user, "first_name", "") if request.user.is_authenticated else "",
        customer_email=getattr(request.user, "email", "") if request.user.is_authenticated else "",
    )

    # 4) Render your checkout page with the exact context names your template expects
    context = {
        "razorpay_key": "rzp_test_1DP5mmOlF5G5ag",
        "order_id": order["id"],
        "amount": "{{ amount|floatformat:2 }} * 100",      # used in JS: "{{ amount|floatformat:2 }} * 100"
        "total_amount": amount_rupees,  # used in <p>Total Amount: ₹{{ total_amount }}</p>
    }
    return render(request, "store/razorpay_payment.html", context)


@csrf_exempt
def payment_success(request):
    """
    Handles POST from Razorpay 'handler' in your template.
    Verifies signature and updates Payment row.
    """
    if request.method != "POST":
        return HttpResponseBadRequest("Invalid request")

    payment_id = request.POST.get("razorpay_payment_id")
    order_id = request.POST.get("razorpay_order_id")
    signature = request.POST.get("razorpay_signature")

    if not (payment_id and order_id and signature):
        return HttpResponseBadRequest("Missing payment params")

    # Verify signature
    try:
        params_dict = {
            "razorpay_order_id": order_id,
            "razorpay_payment_id": "rzp_test_1DP5mmOlF5G5ag",
            "razorpay_signature": signature,
        }
        razorpay_client.utility.verify_payment_signature(params_dict)
        # If no exception: signature is valid
        payment = Payment.objects.get(order_id=order_id)
        payment.payment_id = payment_id
        payment.signature = signature
        payment.status = "Paid"
        payment.save()

        return render(request, "templates/payment_success.html", {"payment": payment})

    except razorpay.errors.SignatureVerificationError:
        # Invalid / tampered
        payment = Payment.objects.filter(order_id=order_id).first()
        if payment:
            payment.status = "Failed"
            payment.save()
        return render(request, "templates/payment_failed.html", {"order_id": order_id})



def payment_handler(request):
    if request.method == "POST":
        selected_app = request.POST.get('selected_app')
        print("Selected Payment App:", selected_app)
        try:
            # Get payment details from the POST data
            payment_id = request.POST.get('razorpay_payment_id')
            order_id = request.POST.get('razorpay_order_id')
            signature = request.POST.get('razorpay_signature')

            # Razorpay client
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

            # Verify the signature to ensure payment is valid
            params_dict = {
                'razorpay_order_id': "rzp_test_1DP5mmOlF5G5ag",
                'razorpay_payment_id': payment_id,
                'razorpay_signature': signature
            }

            client.utility.verify_payment_signature(params_dict)

            # Signature verified, payment is successful
            return render(request, 'templates/payment_success.html', {
                'payment_id': payment_id,
                'order_id': order_id
            })

        except razorpay.errors.SignatureVerificationError:
            # Signature verification failed
            return render(request, 'templates/payment_failed.html', {
                'error': 'Signature verification failed. Payment could not be verified.'
            })

    return render(request, 'templates/payment_failed.html', {
        'error': 'Invalid request method.'
    })
    








# Test Email Function    
def test_email(request):
    send_mail(
        subject='Test Email',
        message='This is a test email from Django.',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=['yourgmail@gmail.com'],  # your email
        fail_silently=False,
    )
    return HttpResponse("✅ Test email sent successfully!")



# Order Receipt
@login_required
def order_receipt(request, order_id):
    try:
        order = Order.objects.get(id=order_id, user=request.user)
        return render(request, 'store/reciept.html', {'order': order})
    except Order.DoesNotExist:
        return redirect('home')



# Buy Now View
@login_required
def buy_view(request):
    cart_items = CartItem.objects.filter(user=request.user)
    if not cart_items:
        return redirect('cart')

    total_price = sum(item.product.price * item.quantity for item in cart_items)

    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        mobile = request.POST.get('mobile')
        address = request.POST.get('address')
        city = request.POST.get('city')
        pincode = request.POST.get('pincode')
        payment_method = request.POST.get('payment_method')
        payment_app = request.POST.get('upi_method') if payment_method == 'Online' else ''

        if not all([first_name, last_name, mobile, address, city, pincode, payment_method]):
            messages.error(request, "Please fill in all required fields.")
            return redirect('checkout')

        order = Order.objects.create(
            user=request.user,
            first_name=first_name,
            last_name=last_name,
            mobile=mobile,
            address=address,
            city=city,
            pincode=pincode,
            phone=mobile,
            payment_method=payment_method,
            payment_app=payment_app,
            status='Pending',
            order_at=timezone.now(),
            product=cart_items[0].product,
            quantity=cart_items[0].quantity,
            total_price=total_price,
            postal_code=pincode
        )

        CartItem.objects.filter(user=request.user).delete()

        if payment_method == 'Online':
            upi_link, qr_code = generate_upi_qr("yourupi@upi", "Mobile Shop", total_price)
            return render(request, 'store/buy.html', {
                'qr_code': qr_code,
                'upi_link': upi_link,
                'payment_app': payment_app,
                'total_price': total_price
            })

        return redirect('order_receipt', order_id=order.id)

    return render(request, 'store/buy.html', {'cart_items': cart_items, 'total_price': total_price})

# QR Code Generator
def generate_upi_qr(upi_id, name, amount):
    upi_link = f"upi://pay?pa={upi_id}&pn={name}&am={amount}&cu=INR"
    qr = qrcode.make(upi_link)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()
    return upi_link, qr_base64

# Logout Success
def logout_success(request):
    return render(request, 'Registration/logout.html')

# Product List
def product_list(request):
    products = Product.objects.all()
    return render(request, 'store/home.html', {'products': products})



def product_detail(request, product_id):
    product = get_object_or_404(MobileProduct, id=product_id)
    return render(request, 'store/product_detail.html', {'product': product})

def contact(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "✅ Your message has been sent successfully!")
            return redirect('contact')  # after save, reload page with success message
    else:
        form = ContactForm()
    
    return render(request, 'store/contact.html', {'form': form})







@login_required
def customer_page(request):
    customer = request.user.customer  # Assuming one-to-one User-Customer relationship
    orders = Order.objects.filter(customer=customer).order_by('-date_ordered')
    return render(request, 'store/customer.html', {'customer': customer, 'orders': orders})



def generate_invoice_pdf(request, order_id):
    order = Order.objects.get(id=order_id, user=request.user)
    template_path = 'store/invoice_template.html'
    context = {'order': order}
    template = get_template(template_path)
    html = template.render(context)
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="order_{order_id}_receipt.pdf"'

    pisa_status = pisa.CreatePDF(html, dest=response)
    if pisa_status.err:
        return HttpResponse('PDF generation failed')
    return response


def order_success(request):
    return render(request, 'store/order_success.html')



# store/views.py
from django.shortcuts import render
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import razorpay
from .models import Order

client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

def initiate_payment(request):
    if request.method == "POST":
        name = request.POST['name']
        amount = int(request.POST['amount']) * 100  # Razorpay requires amount in paise
        email = request.POST['email']
        phone = request.POST['phone']

        order_data = {
            'amount': amount,
            'currency': 'INR',
            'payment_capture': '1'
        }

        razorpay_order = client.order.create(data=order_data)

        order = Order.objects.create(
            customer_name=name,
            amount=amount / 100,
            email=email,
            phone=phone,
            razorpay_order_id=razorpay_order['id']
        )

        context = {
            'order': order,
            'order_id': razorpay_order['id'],
            'razorpay_key_id': settings.RAZORPAY_KEY_ID,
            'amount': amount,
            'name': name,
            'email': email,
            'phone': phone
        }

        return render(request, 'store/payment_page.html', context)
    return render(request, 'store/initiate_payment.html')





# def start_payment(request):
#     # Create Razorpay client
#     client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

#     amount = 50000  # amount in paise (₹500)
#     currency = 'INR'
#     receipt = 'order_rcptid_11'

#     # Create an order
#     order = client.order.create({
#         'amount': amount,
#         'currency': currency,
#         'payment_capture': '1',  # auto-capture
#         'receipt': receipt
#     })

#     context = {
#         'order_id': order['id'],
#         'amount': amount,
#         'key_id': settings.RAZORPAY_KEY_ID
#     }
#     return render(request, 'payment_page.html', context)


# Razorpay client setup
razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

def payment_page(request):
    amount = 1500 * 100   # Razorpay works in paise (so 1500 INR = 150000 paise)

    # Create Razorpay Order
    order_data = {
        "amount": amount,
        "currency": "INR",
        "payment_capture": "1"
    }
    order = razorpay_client.order.create(order_data)

    # Save in DB
    payment = Payment.objects.create(
        order_id=order["id"],
        amount=1500,
        status="Created"
    )

    context = {
        "key_id": settings.RAZORPAY_KEY_ID,
        "amount": amount,
        "order_id": order["id"],
    }
    return render(request, "store/payment_page.html", context)


# @csrf_exempt
# def payment_success(request):
#     if request.method == "POST":
#         payment_id = request.POST.get("razorpay_payment_id")
#         order_id = request.POST.get("razorpay_order_id")
#         signature = request.POST.get("razorpay_signature")

#         try:
#             # Verify payment signature
#             params_dict = {
#                 "razorpay_order_id": order_id,
#                 "razorpay_payment_id": payment_id,
#                 "razorpay_signature": signature
#             }
#             razorpay_client.utility.verify_payment_signature(params_dict)

#             # Update payment record
#             payment = Payment.objects.get(order_id=order_id)
#             payment.payment_id = payment_id
#             payment.signature = signature
#             payment.status = "Paid"
#             payment.save()

#             return render(request, "store/payment_success.html", {"payment": payment})

#         except:
#             # Mark as failed
#             payment = Payment.objects.filter(order_id=order_id).first()
#             if payment:
#                 payment.status = "Failed"
#                 payment.save()
#             return render(request, "store/payment_failed.html")
#     return redirect("payment_page")
