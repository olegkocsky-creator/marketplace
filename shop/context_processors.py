from .models import CartItem, Favorite, Category


def cart_and_favorites(request):
    if request.user.is_authenticated:
        cart_count = CartItem.objects.filter(user=request.user).count()
        fav_count = Favorite.objects.filter(user=request.user).count()
    else:
        cart_count = 0
        fav_count = 0
    return {
        'cart_count': cart_count,
        'fav_count': fav_count,
        'nav_categories': Category.objects.all()[:6],
    }
