from django.db import models
from django.contrib.auth.models import User
# Create your models here.

class Profile(models.Model):
    Role_CHOICES=(('user','User'),('seller','Seller'),)
    user=models.OneToOneField(User,on_delete=models.CASCADE)
    role=models.CharField(max_length=10,choices=Role_CHOICES,default='user')

    def __str__(self):
        return f"{self.user.username}-{self.role}"

CATEGORY_CHOICES=[
    ('indoor','Indoor Plants'),
    ('outdoor','Outdoor Plants'),
    ('flowering','Flowering Plants'),
    ('succulent','Succulents'),
    ('herb','Herbal Plants'),
    ('bonsai','Bonsai Plants'),
]

class Product(models.Model):
    seller=models.ForeignKey(User,on_delete=models.CASCADE)
    name=models.CharField(max_length=100)
    description=models.TextField()
    price=models.DecimalField(max_digits=8,decimal_places=2)
    category=models.CharField(max_length=20,choices=CATEGORY_CHOICES)
    image = models.ImageField(upload_to='product_images/')
    stock=models.PositiveIntegerField(default=0)
    created_at=models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Cart(models.Model):
    user=models.ForeignKey(User,on_delete=models.CASCADE)
    product=models.ForeignKey(Product,on_delete=models.CASCADE)
    quantity=models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.user.username} - {self.product.name}"

class Order(models.Model):
    user=models.ForeignKey(User,on_delete=models.CASCADE)
    total_amount=models.DecimalField(max_digits=10,decimal_places=2)
    address=models.TextField()
    phone=models.CharField(max_length=10)
    created_at=models.DateTimeField(auto_now_add=True)
    status=models.CharField(max_length=20,choices=[('pending','Pending'),('confirmed','Confirmed'),('shipped','Shipped'),('delivered','Delivered')],
                            default='pending')

    def __str__(self):
        return f"Order {self.id} by {self.user.username}"

class OrderItem(models.Model):
    order=models.ForeignKey(Order, on_delete=models.CASCADE,related_name='items')
    product=models.ForeignKey(Product,on_delete=models.SET_NULL,null=True)
    quantity=models.PositiveIntegerField(default=1)
    price=models.DecimalField(max_digits=8, decimal_places=2)

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"


