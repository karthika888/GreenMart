from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Product

class CustomUserCreationForm(UserCreationForm):
    ROLE_CHOICES=(
    ('user','User'),
    ('seller','Seller'),
    )

    role=forms.ChoiceField(choices=ROLE_CHOICES,label="Register as")

    class Meta:
        model=User
        fields=['username','password1','password2','role']

class ProductForm(forms.ModelForm):
    class Meta:
        model=Product
        fields=['name','description','price','category','image','stock']
        widgets={
            'description':forms.Textarea(attrs={'rows':3}),
        }