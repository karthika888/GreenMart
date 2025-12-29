from django.shortcuts import render,redirect

from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import authenticate,login,logout
from django.contrib import messages


from .models import Profile,Product,Cart,Order,OrderItem
from .forms import CustomUserCreationForm,ProductForm

from django.contrib.auth.decorators import login_required

from django.shortcuts import get_object_or_404

from random import sample

from django.db.models import Sum
from django.db.models.functions import TruncMonth


from django.utils.timezone import now
from datetime import timedelta

from django.contrib.admin.views.decorators import staff_member_required

from django.contrib.auth.models import User

import razorpay
from django.conf import settings



from django.views.decorators.csrf import csrf_exempt









# Create your views here.
def homepage(request):

    products=Product.objects.all()

    new_arrivals=products.order_by('-id')[:4]

    recommended=products.order_by('?')[:4]

    return render(request,'homepage.html',{"recommended":recommended,"new_arrivals": new_arrivals })


def user_register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)  
            role = form.cleaned_data.get('role')


            if role == 'seller':
                user.is_active = False
            else:
                user.is_active = True

            user.save()

            Profile.objects.create(user=user, role=role)

            if role == 'seller':
                messages.success(request, "Signup successful! Wait for admin approval.")
            else:
                messages.success(request, "Account created successfully! You can now log in.")

    else:
        form = CustomUserCreationForm()

    return render(request, 'user_register.html', {'form': form})



def loginpage(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:

            login(request, user)


            if user.is_staff:
                return redirect("manage_sellers")


            profile = Profile.objects.get(user=user)

            if profile.role == 'seller':
                return redirect("seller_dashboard")
            else:
                return redirect("homepage")

        else:
            messages.error(request, "Invalid username or password")

    return render(request, "loginpage.html")




def user_home(request):
    return render(request,"user_home.html")





@login_required
def seller_dashboard(request):
    seller = request.user


    products = Product.objects.filter(seller=seller)


    order_items = OrderItem.objects.filter(product__seller=seller)


    orders = Order.objects.filter(items__product__seller=seller).distinct()


    total_products = products.count()
    total_orders = orders.count()
    total_earnings = order_items.aggregate(total=Sum('price'))['total'] or 0


    low_stock_count = products.filter(stock__lt=5).count()


    monthly_earnings = (
        order_items
        .values(month=TruncMonth('order__created_at'))
        .annotate(total=Sum('price'))
        .order_by('-month')
    )


    recent_orders = orders.order_by('-created_at')[:5]

    return render(request, 'seller_dashboard.html', {
        'products': products,
        'orders': orders,
        'total_products': total_products,
        'total_orders': total_orders,
        'total_earnings': total_earnings,
        'low_stock_count': low_stock_count,
        'monthly_earnings': monthly_earnings,
        'recent_orders': recent_orders,
    })


@login_required
def add_product(request):
    if request.method=='POST':
        form = ProductForm(request.POST,request.FILES)
        if form.is_valid():
            product=form.save(commit=False)
            product.seller=request.user
            product.save()
            return render(request,"add_product.html",{'form':ProductForm(),'success':'Plant added successfully!'})

    else:
        form=ProductForm()
        return render(request,"add_product.html",{'form':form})

@login_required
def view_products(request):
    category=request.GET.get('category')
    search=request.GET.get('searchtext','')

    products=Product.objects.all()

    if category:
        products=products.filter(category=category)

    if search:
        products=products.filter(name__istartswith=search)

    # else:
    #     products=Product.objects.all()

    return render(request,'view_products.html',{'products':products,'search':search})

@login_required
def product_detail(request,id):
    product=Product.objects.get(id=id)
    return render(request,'product_detail.html',{'product':product})



@login_required
def add_to_cart(request,product_id):
    product=get_object_or_404(Product,id=product_id)

    if product.stock <= 0:
        messages.error(request, "This product is out of stock.")
        return redirect('view_products')

    cart_item, created = Cart.objects.get_or_create(
        user=request.user,
        product=product
    )

    if not created:
        cart_item.quantity +=1
        cart_item.save()

    messages.success(request,"Product added to cart!")
    return redirect('view_products')

@login_required
def cart_page(request):
    cart_items=Cart.objects.filter(user=request.user)

    total_price=sum(item.product.price * item.quantity for item in cart_items)
    return render(request,'cart_page.html',{'cart_items':cart_items,'total_price':total_price})

def logout_view(request):
    logout(request)
    return redirect('homepage')

@login_required
def increase_quantity(request,item_id):
    item=get_object_or_404(Cart,id=item_id,user=request.user)
    item.quantity+=1
    item.save()
    return redirect('cart_page')

@login_required
def decrease_quantity(request,item_id):
    item=get_object_or_404(Cart,id=item_id,user=request.user)

    if item.quantity > 1:
        item.quantity -=1
        item.save()

    else:
        item.delete()

    return redirect('cart_page')

@login_required
def remove_item(request,item_id):
    item=get_object_or_404(Cart,id=item_id,user=request.user)
    item.delete()
    return redirect('cart_page')

@login_required
def checkout(request):
    cart_items=Cart.objects.filter(user=request.user)

    total_price=0
    for item in cart_items:
        item.total=item.product.price*item.quantity
        total_price +=item.total


    return render(request,'checkout.html',{'cart_items':cart_items,'total_price':total_price})

@login_required
def place_order(request):
    if request.method=='POST':
        name=request.POST.get("name")
        phone=request.POST.get("phone")
        address=request.POST.get("address")

        cart_items=Cart.objects.filter(user=request.user)

        if not cart_items.exists():
            messages.error(request,"Your cart is empty.")
            return redirect('cart_page')

        for item in cart_items:
            if item.product.stock < item.quantity:
                messages.error(request,f"Not enough stock for {item.product.name}. Only {item.product.stock} left.")
                return redirect('checkout')

        total_amount=sum(item.product.price * item.quantity for item in cart_items)

        order = Order.objects.create(
            user=request.user,
            total_amount=total_amount,
            address=address,
            phone=phone
        )

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price=item.product.price
            )

            item.product.stock -=item.quantity
            item.product.save()

        cart_items.delete()



        messages.success(request,"Order placed successfully")
        return redirect('order_success')

    return redirect('order_success')



def order_success(request):
    return render(request,"order_success.html")

@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')

    for order in orders:
        order.total_items = order.items.count()

    return render(request, 'order_history.html', {'orders': orders})

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    order_items = OrderItem.objects.filter(order=order)

    return render(request, 'order_detail.html', {
        'order': order,
        'order_items': order_items
    })

def update_order_status(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    if request.method == "POST":
        new_status = request.POST.get("status")
        order.status = new_status
        order.save()
        # messages.success(request, "Order status updated successfully!")
        return redirect("seller_dashboard")

    return redirect("seller_dashboard")




def seller_signup(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]

        user = User.objects.create_user(username=username, password=password)
        user.is_active = False
        user.save()

        Profile.objects.create(user=user, role="seller")

        messages.success(request, "Signup successful! Wait for admin approval.")
        return redirect('login')

    return render(request, "seller_signup.html")



@staff_member_required
def manage_sellers(request):
    sellers = Profile.objects.filter(role="seller").select_related("user")
    return render(request, "manage_sellers.html", {"sellers": sellers})

@staff_member_required
def approve_seller(request, user_id):
    user = User.objects.get(id=user_id)
    user.is_active = True
    user.save()
    messages.success(request, f"{user.username} has been approved!")
    return redirect("manage_sellers")


@staff_member_required
def block_seller(request, user_id):
    user = User.objects.get(id=user_id)
    user.is_active = False
    user.save()
    messages.error(request, f"{user.username} has been blocked!")
    return redirect("manage_sellers")









@login_required
def start_payment(request):
    if request.method == "POST":
        name = request.POST.get("name")
        phone = request.POST.get("phone")
        address = request.POST.get("address")

        # Save temporarily in session (not creating order yet)
        request.session["checkout_name"] = name
        request.session["checkout_phone"] = phone
        request.session["checkout_address"] = address

        cart_items = Cart.objects.filter(user=request.user)
        total_price = sum(item.product.price * item.quantity for item in cart_items)

        # Razorpay order creation
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        razorpay_order = client.order.create({
            "amount": int(total_price * 100),
            "currency": "INR",
            "payment_capture": 1,
        })

        context = {
            "order_id": razorpay_order['id'],
            "razorpay_key": settings.RAZORPAY_KEY_ID,
            "amount": total_price,
        }

        return render(request, "payment_page.html", context)

    return redirect("checkout")


@csrf_exempt
@login_required
def payment_success(request):
    if request.method == "POST":
        data = request.POST
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


        try:
            client.utility.verify_payment_signature({
                "razorpay_order_id": data["razorpay_order_id"],
                "razorpay_payment_id": data["razorpay_payment_id"],
                "razorpay_signature": data["razorpay_signature"],
            })
        except:
            return HttpResponse("Payment verification failed")


        name = request.session.get("checkout_name")
        phone = request.session.get("checkout_phone")
        address = request.session.get("checkout_address")


        cart_items = Cart.objects.filter(user=request.user)
        total_amount = sum(item.product.price * item.quantity for item in cart_items)

        order = Order.objects.create(
            user=request.user,
            total_amount=total_amount,
            address=address,
            phone=phone,
            payment_id=data["razorpay_payment_id"],
            status="Paid"
        )

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price=item.product.price,
            )
            item.product.stock -= item.quantity
            item.product.save()

        cart_items.delete()

        return redirect("order_success")

