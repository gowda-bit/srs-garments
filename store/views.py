from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm

from .models import Product, Order
from .forms import RegisterForm

def index(request):
    products = Product.objects.all().order_by("-id")
    return render(request, "index.html", {"products": products})

def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, "product_detail.html", {"product": product})

# ---- Session Cart helpers ----
def _get_cart(session):
    return session.setdefault("cart", {})  # {product_id: qty}

def cart_view(request):
    cart = _get_cart(request.session)
    items = []
    total = 0
    for pid, qty in cart.items():
        try:
            p = Product.objects.get(pk=pid)
            sub = p.price * qty
            items.append({"product": p, "qty": qty, "subtotal": sub})
            total += sub
        except Product.DoesNotExist:
            pass
    return render(request, "cart.html", {"items": items, "total": total})

def cart_add(request, pk):
    product = get_object_or_404(Product, pk=pk)
    qty = int(request.POST.get("qty", 1))
    cart = _get_cart(request.session)
    cart[str(product.id)] = cart.get(str(product.id), 0) + max(1, qty)
    request.session.modified = True
    messages.success(request, f"Added {product.name} to cart.")
    return redirect("cart")

def cart_remove(request, pk):
    cart = _get_cart(request.session)
    cart.pop(str(pk), None)
    request.session.modified = True
    messages.info(request, "Item removed from cart.")
    return redirect("cart")

@login_required
def checkout(request):
    cart = _get_cart(request.session)
    if not cart:
        messages.warning(request, "Your cart is empty.")
        return redirect("index")

    # Create simple one-line orders (one product per order)
    for pid, qty in list(cart.items()):
        try:
            p = Product.objects.get(pk=pid)
            Order.objects.create(user=request.user, product=p, quantity=qty)
        except Product.DoesNotExist:
            pass

    # clear cart
    request.session["cart"] = {}
    request.session.modified = True
    messages.success(request, "Order placed successfully!")
    return redirect("index")

# ---- Auth ----
def login_view(request):
    if request.user.is_authenticated:
        return redirect("index")
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        return redirect("index")
    return render(request, "login.html", {"form": form})

def logout_view(request):
    logout(request)
    return redirect("index")

def register_view(request):
    if request.user.is_authenticated:
        return redirect("index")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("index")
    return render(request, "register.html", {"form": form})
