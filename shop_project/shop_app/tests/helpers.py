from django.contrib.auth.models import User

from shop_app.models import (
    AnimalSubtype, AnimalType, Category, Manufacturer, OrderStatus, PaymentMethod,
    PickupPoint, Product, Review,
)

PASSWORD = 'Zoo!Shop2026'


def make_user(username='buyer', password=PASSWORD, **extra):
    return User.objects.create_user(username=username, password=password, **extra)


def make_product(name='Корм', price=1000, quantity=10, category=None, manufacturer=None, **extra):
    category = category or Category.objects.get_or_create(name='Корма')[0]
    manufacturer = manufacturer or Manufacturer.objects.get_or_create(name='Royal Canin')[0]
    return Product.objects.create(
        name=name, description='Описание', price=price, weight=1000,
        quantity=quantity, category=category, manufacturer=manufacturer, **extra
    )


def make_subtype(type_name='Собаки', name='Щенки'):
    animal_type = AnimalType.objects.get_or_create(name=type_name)[0]
    return AnimalSubtype.objects.get_or_create(animal_type=animal_type, name=name)[0]


def make_review(product, user, rating, text='Отзыв'):
    return Review.objects.create(product=product, user=user, rating=rating, text=text)


def make_order_refs():
    point = PickupPoint.objects.create(name='Пункт 1', address='ул. Ленина, 1')
    payment = PaymentMethod.objects.create(name='Картой при получении')
    return point, payment


def names(response):
    """Наименования товаров, выведенных в каталоге."""
    return sorted(p.name for p in response.context['products'])
