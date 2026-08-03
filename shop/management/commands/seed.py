import random
from io import BytesIO
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from PIL import Image, ImageDraw, ImageFont
from shop.models import (Category, Brand, Product, Review,
                         PromoCode, Order, OrderItem)

CATS = [
    ('Электроника', 'electronics'),
    ('Одежда', 'clothing'),
    ('Дом и сад', 'home'),
    ('Спорт', 'sport'),
    ('Красота', 'beauty'),
]
BRANDS = ['Xiaomi', 'Samsung', 'Nike', 'Adidas', 'Bosch', 'L\'Oreal', 'Apple', 'Zara']
COLORS = ['#F1690E', '#6b7280', '#374151', '#ff8a3d', '#9ca3af', '#d4560a']

ITEMS = {
    'electronics': ['Смартфон', 'Наушники', 'Ноутбук', 'Смарт-часы', 'Планшет', 'Колонка', 'Телевизор', 'Зарядка'],
    'clothing': ['Футболка', 'Джинсы', 'Куртка', 'Кроссовки', 'Худи', 'Рубашка', 'Платье', 'Шапка'],
    'home': ['Пылесос', 'Чайник', 'Лампа', 'Плед', 'Кастрюля', 'Ваза', 'Кресло', 'Штора'],
    'sport': ['Гантели', 'Коврик', 'Мяч', 'Велосипед', 'Скакалка', 'Эспандер', 'Рюкзак', 'Бутылка'],
    'beauty': ['Крем', 'Шампунь', 'Помада', 'Тушь', 'Духи', 'Маска', 'Лосьон', 'Сыворотка'],
}

REVIEW_TEXTS = [
    'Отличный товар, всем рекомендую!',
    'Пришло быстро, качество хорошее.',
    'Соответствует описанию, доволен покупкой.',
    'Нормально за свои деньги.',
    'Могло быть и лучше, но в целом ок.',
    'Супер! Заказываю уже второй раз.',
]


def make_image(text, color):
    img = Image.new('RGB', (400, 400), '#f3f4f6')
    d = ImageDraw.Draw(img)
    d.rectangle([40, 40, 360, 360], fill=color)
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
    except Exception:
        font = ImageFont.load_default()
    bbox = d.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    d.text(((400 - w) / 2, 180), text, fill='white', font=font)
    buf = BytesIO()
    img.save(buf, 'PNG')
    return ContentFile(buf.getvalue())


class Command(BaseCommand):
    help = 'Fill DB with demo data'

    def handle(self, *args, **opts):
        self.stdout.write('Seeding...')
        Product.objects.all().delete()
        Category.objects.all().delete()
        Brand.objects.all().delete()
        PromoCode.objects.all().delete()

        cats = {slug: Category.objects.create(name=name, slug=slug) for name, slug in CATS}
        brands = [Brand.objects.create(name=b) for b in BRANDS]

        PromoCode.objects.create(code='CODEX10', discount_percent=10)
        PromoCode.objects.create(code='SALE25', discount_percent=25)
        PromoCode.objects.create(code='WELCOME', discount_percent=15)

        # users
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@codexpay.local', 'admin123')
        demo, created = User.objects.get_or_create(username='user')
        if created:
            demo.set_password('user1234')
            demo.save()
        users = [demo]

        count = 0
        for slug, names in ITEMS.items():
            for name in names:
                for variant in range(1, 4):
                    price = random.choice([1490, 2990, 4990, 9990, 15990, 790, 24990])
                    old = price + random.choice([0, 0, 500, 1000, 3000])
                    color = random.choice(COLORS)
                    p = Product.objects.create(
                        name=f'{name} {brands[count % len(brands)].name} v{variant}',
                        description=f'Качественный товар из категории «{cats[slug].name}». '
                                    f'Идеально подходит для повседневного использования. Гарантия 12 месяцев.',
                        price=price,
                        old_price=old if old > price else None,
                        category=cats[slug],
                        brand=random.choice(brands),
                        stock=random.randint(5, 200),
                    )
                    p.image.save(f'p{p.id}.png', make_image(name, color), save=True)
                    # reviews
                    for _ in range(random.randint(0, 3)):
                        try:
                            Review.objects.create(
                                product=p, user=random.choice(users),
                                rating=random.randint(3, 5),
                                text=random.choice(REVIEW_TEXTS),
                            )
                        except Exception:
                            pass
                    count += 1

        # sample order
        prods = list(Product.objects.all()[:3])
        order = Order.objects.create(user=demo, status='in_transit',
                                     address='Москва, ул. Пример, 1', total=0, paid=True)
        tot = 0
        for pr in prods:
            OrderItem.objects.create(order=order, product=pr, price=pr.price, quantity=1)
            tot += pr.price
        order.total = tot
        order.save()

        self.stdout.write(self.style.SUCCESS(
            f'Готово! {count} товаров, {len(cats)} категорий, промокоды: CODEX10, SALE25, WELCOME'))
