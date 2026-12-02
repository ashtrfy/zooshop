from django.test import TestCase
from django.urls import reverse

from shop_app.models import Category, Manufacturer

from .helpers import make_product, make_review, make_subtype, make_user, names


class CatalogFilterTests(TestCase):
    def get(self, **params):
        return self.client.get(reverse('catalog'), params)

    def test_catalog_shows_all_products(self):  # ТК-2.1
        make_product('Корм А')
        make_product('Корм Б')
        response = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(names(response), ['Корм А', 'Корм Б'])

    def test_filter_by_animal_type(self):  # ТК-2.2
        dog, cat = make_subtype('Собаки', 'Взрослые'), make_subtype('Кошки', 'Взрослые')
        make_product('Для собак').subtypes.add(dog)
        make_product('Для кошек').subtypes.add(cat)
        response = self.get(type=dog.animal_type_id)
        self.assertEqual(names(response), ['Для собак'])

    def test_product_with_two_subtypes_is_not_duplicated(self):
        puppy, adult = make_subtype('Собаки', 'Щенки'), make_subtype('Собаки', 'Взрослые')
        make_product('Универсальный').subtypes.add(puppy, adult)
        response = self.get(type=puppy.animal_type_id)
        self.assertEqual(names(response), ['Универсальный'])

    def test_filter_by_category(self):  # ТК-2.3
        toys = Category.objects.create(name='Игрушки')
        make_product('Корм')
        make_product('Мячик', category=toys)
        self.assertEqual(names(self.get(category=toys.id)), ['Мячик'])

    def test_several_values_of_one_criterion(self):  # ТК-2.4
        royal = Manufacturer.objects.create(name='Royal Canin')
        purina = Manufacturer.objects.create(name='Purina')
        other = Manufacturer.objects.create(name='Trixie')
        make_product('A', manufacturer=royal)
        make_product('B', manufacturer=purina)
        make_product('C', manufacturer=other)
        response = self.client.get(reverse('catalog'), {'manufacturer': [royal.id, purina.id]})
        self.assertEqual(names(response), ['A', 'B'])

    def test_price_range_is_inclusive(self):  # ТК-2.5
        for name, price in (('p250', 250), ('p900', 900), ('p1000', 1000),
                            ('p2000', 2000), ('p2500', 2500), ('p3000', 3000)):
            make_product(name, price=price)
        response = self.get(price_min=1000, price_max=2500)
        self.assertEqual(names(response), ['p1000', 'p2000', 'p2500'])

    def test_filter_by_min_rating(self):  # ТК-2.6
        a, b, c = make_product('A'), make_product('B'), make_product('C')
        u1, u2 = make_user('u1'), make_user('u2')
        make_review(a, u1, 5); make_review(a, u2, 4)      # средний 4,5
        make_review(b, u1, 3); make_review(b, u2, 3)      # средний 3
        response = self.get(rating=4)                      # C без отзывов
        self.assertEqual(names(response), ['A'])

    def test_combination_of_criteria(self):  # ТК-2.7
        dog = make_subtype('Собаки', 'Взрослые')
        royal = Manufacturer.objects.create(name='Royal Canin')
        purina = Manufacturer.objects.create(name='Purina')
        ok = make_product('Подходит', price=2000, manufacturer=royal)
        ok.subtypes.add(dog)
        wrong_price = make_product('Дорогой', price=9000, manufacturer=royal)
        wrong_price.subtypes.add(dog)
        wrong_maker = make_product('Другой производитель', price=2000, manufacturer=purina)
        wrong_maker.subtypes.add(dog)
        response = self.get(type=dog.animal_type_id, manufacturer=royal.id, price_max=3000)
        self.assertEqual(names(response), ['Подходит'])

    def test_search_by_name_ignores_case(self):  # ТК-2.8
        make_product('Royal Canin Mini')
        make_product('Whiskas')
        self.assertEqual(names(self.get(q='ROYAL')), ['Royal Canin Mini'])

    def test_no_products_found(self):  # ТК-2.9
        make_product('Корм', price=1000)
        response = self.get(price_min=1000000)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(names(response), [])

    def test_invalid_parameters_are_ignored(self):
        make_product('Корм')
        response = self.get(price_min='abc')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(names(response), ['Корм'])
