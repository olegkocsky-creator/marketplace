from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import (Product, Category, Brand, Review, Favorite,
                     CartItem, PromoCode, Order, OrderItem)
from .forms import RegisterForm, ReviewForm, ProfileForm


def home(request):
    products = Product.objects.select_related('category', 'brand').all()

    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', '')
    brand = request.GET.get('brand', '')
    price_min = request.GET.get('price_min', '')
    price_max = request.GET.get('price_max', '')
    sort = request.GET.get('sort', '')

    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if category:
        products = products.filter(category__slug=category)
    if brand:
        products = products.filter(brand__id=brand)
    if price_min:
        products = products.filter(price__gte=price_min)
    if price_max:
        products = products.filter(price__lte=price_max)

    if sort == 'price_asc':
        products = products.order_by('price')
    elif sort == 'price_desc':
        products = products.order_by('-price')
    elif sort == 'new':
        products = products.order_by('-created')

    paginator = Paginator(products, 8)
    page = request.GET.get('page')
    page_obj = paginator.get_page(page)

    fav_ids = []
    if request.user.is_authenticated:
        fav_ids = list(Favorite.objects.filter(user=request.user).values_list('product_id', flat=True))

    params = request.GET.copy()
    params.pop('page', None)

    context = {
        'page_obj': page_obj,
        'categories': Category.objects.all(),
        'brands': Brand.objects.all(),
        'fav_ids': fav_ids,
        'q': q, 'sel_category': category, 'sel_brand': brand,
        'price_min': price_min, 'price_max': price_max, 'sort': sort,
        'querystring': params.urlencode(),
        'perks': [
            ('🚚', 'Быстрая доставка', 'от 1 дня'),
            ('🔒', 'Безопасная оплата', 'картой онлайн'),
            ('↩️', 'Лёгкий возврат', '14 дней'),
            ('🎁', 'Промокоды', 'скидки до 25%'),
        ],
    }
    return render(request, 'shop/home.html', context)


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    reviews = product.reviews.select_related('user')
    is_fav = False
    user_review = None
    if request.user.is_authenticated:
        is_fav = Favorite.objects.filter(user=request.user, product=product).exists()
        user_review = reviews.filter(user=request.user).first()

    if request.method == 'POST' and request.user.is_authenticated:
        form = ReviewForm(request.POST, instance=user_review)
        if form.is_valid():
            r = form.save(commit=False)
            r.product = product
            r.user = request.user
            r.save()
            messages.success(request, 'Отзыв сохранён')
            return redirect('product_detail', pk=pk)
    else:
        form = ReviewForm(instance=user_review)

    return render(request, 'shop/product_detail.html', {
        'product': product, 'reviews': reviews,
        'is_fav': is_fav, 'form': form,
    })


def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Добро пожаловать в CodexPay!')
            return redirect('home')
    else:
        form = RegisterForm()
    return render(request, 'shop/register.html', {'form': form})


@login_required
def profile(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль обновлён')
            return redirect('profile')
    else:
        form = ProfileForm(instance=request.user)
    orders = request.user.orders.all()
    return render(request, 'shop/profile.html', {'form': form, 'orders': orders})


@login_required
def toggle_favorite(request, pk):
    product = get_object_or_404(Product, pk=pk)
    fav, created = Favorite.objects.get_or_create(user=request.user, product=product)
    if not created:
        fav.delete()
    return redirect(request.META.get('HTTP_REFERER', 'home'))


@login_required
def favorites(request):
    favs = Favorite.objects.filter(user=request.user).select_related('product')
    fav_ids = list(favs.values_list('product_id', flat=True))
    return render(request, 'shop/favorites.html', {'favorites': favs, 'fav_ids': fav_ids})


@login_required
def add_to_cart(request, pk):
    product = get_object_or_404(Product, pk=pk)
    item, created = CartItem.objects.get_or_create(user=request.user, product=product)
    if not created:
        item.quantity += 1
        item.save()
    messages.success(request, f'«{product.name}» добавлен в корзину')
    return redirect(request.META.get('HTTP_REFERER', 'home'))


@login_required
def cart(request):
    items = CartItem.objects.filter(user=request.user).select_related('product')
    subtotal = sum(i.total for i in items)
    discount = Decimal('0')
    promo = None
    code = request.session.get('promo')
    if code:
        promo = PromoCode.objects.filter(code=code, active=True).first()
        if promo:
            discount = subtotal * Decimal(promo.discount_percent) / Decimal('100')
    total = subtotal - discount

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'promo':
            entered = request.POST.get('promo', '').strip()
            if PromoCode.objects.filter(code=entered, active=True).exists():
                request.session['promo'] = entered
                messages.success(request, 'Промокод применён')
            else:
                messages.error(request, 'Неверный промокод')
            return redirect('cart')
        if action == 'remove':
            CartItem.objects.filter(user=request.user, id=request.POST.get('item_id')).delete()
            return redirect('cart')
        if action == 'qty':
            it = CartItem.objects.filter(user=request.user, id=request.POST.get('item_id')).first()
            if it:
                it.quantity = max(1, int(request.POST.get('quantity', 1)))
                it.save()
            return redirect('cart')

    return render(request, 'shop/cart.html', {
        'items': items, 'subtotal': subtotal,
        'discount': discount, 'total': total, 'promo': promo,
    })


@login_required
def checkout(request):
    items = CartItem.objects.filter(user=request.user).select_related('product')
    if not items:
        messages.error(request, 'Корзина пуста')
        return redirect('cart')

    subtotal = sum(i.total for i in items)
    discount = Decimal('0')
    promo = None
    code = request.session.get('promo')
    if code:
        promo = PromoCode.objects.filter(code=code, active=True).first()
        if promo:
            discount = subtotal * Decimal(promo.discount_percent) / Decimal('100')
    total = subtotal - discount

    if request.method == 'POST':
        order = Order.objects.create(
            user=request.user, address=request.POST.get('address', ''),
            promo=promo, total=total, status='paid', paid=True,
        )
        for i in items:
            OrderItem.objects.create(order=order, product=i.product,
                                     price=i.product.price, quantity=i.quantity)
        items.delete()
        request.session.pop('promo', None)
        messages.success(request, f'Заказ #{order.id} оплачен!')
        return redirect('order_detail', pk=order.id)

    return render(request, 'shop/checkout.html', {
        'items': items, 'subtotal': subtotal,
        'discount': discount, 'total': total, 'promo': promo,
    })


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    tracker = [
        ('paid', 'Оплачен'),
        ('shipped', 'Собран'),
        ('in_transit', 'В пути'),
        ('delivered', 'Доставлен'),
    ]
    order_flow = ['paid', 'shipped', 'in_transit', 'delivered']
    if order.status in order_flow:
        idx = order_flow.index(order.status)
    elif order.status == 'cancelled':
        idx = -1
    else:
        idx = 0
    done_steps = order_flow[:idx + 1] if idx >= 0 else []
    progress = int(idx / (len(order_flow) - 1) * 100) if idx > 0 else 0
    return render(request, 'shop/order_detail.html', {
        'order': order, 'tracker': tracker,
        'done_steps': done_steps, 'progress': progress,
    })


# ---------- AJAX endpoints ----------

@require_POST
def ajax_add_to_cart(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'auth': True}, status=401)
    product = get_object_or_404(Product, pk=pk)
    item, created = CartItem.objects.get_or_create(user=request.user, product=product)
    if not created:
        item.quantity += 1
        item.save()
    count = CartItem.objects.filter(user=request.user).count()
    return JsonResponse({'ok': True, 'cart_count': count, 'name': product.name})


@require_POST
def ajax_toggle_favorite(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'auth': True}, status=401)
    product = get_object_or_404(Product, pk=pk)
    fav, created = Favorite.objects.get_or_create(user=request.user, product=product)
    if not created:
        fav.delete()
    count = Favorite.objects.filter(user=request.user).count()
    return JsonResponse({'ok': True, 'active': created, 'fav_count': count})


def ajax_quick_view(request, pk):
    p = get_object_or_404(Product, pk=pk)
    return JsonResponse({
        'ok': True,
        'id': p.id,
        'name': p.name,
        'price': f'{p.price:.0f}',
        'old_price': f'{p.old_price:.0f}' if p.old_price else None,
        'discount': p.discount_percent,
        'description': p.description,
        'image': p.image.url if p.image else '',
        'rating': p.avg_rating,
        'reviews': p.reviews_count,
        'category': p.category.name,
        'brand': p.brand.name if p.brand else '',
        'url': f'/product/{p.id}/',
    })
