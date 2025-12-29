from django.contrib import admin

from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin
# Register your models here.
from .models import Profile,Product,Cart,Order,OrderItem




class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'is_active', 'is_staff')
    list_filter = ('is_active', 'is_staff')

    # show seller role inside the user page
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('profile')

    def is_seller(self, obj):
        return obj.profile.role == "seller"
    is_seller.short_description = "Seller?"


# Remove default User admin
admin.site.unregister(User)

# Add custom User admin
admin.site.register(User, CustomUserAdmin)

admin.site.register(Profile)
admin.site.register(Product)
admin.site.register(Cart)
admin.site.register(Order)
admin.site.register(OrderItem)