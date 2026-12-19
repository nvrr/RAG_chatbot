
from fastapi import APIRouter

from app.modules.rag.router import rag_router
from app.modules.users.router import user_router
from app.modules.email.router import email_router
from app.modules.auth.router import auth_router
from app.modules.roles.router import role_router
from app.modules.products.router import products_router
from app.modules.wishlist.router import wishlist_router
from app.modules.cart.router import cart_router
from app.modules.orders.router import order_router
from app.modules.payments.router import payment_router
from app.modules.conversations.router import conversations_router


api_router = APIRouter()

api_router.include_router(rag_router)
api_router.include_router(user_router)
api_router.include_router(email_router)
api_router.include_router(auth_router)
api_router.include_router(role_router)
api_router.include_router(products_router)
api_router.include_router(wishlist_router)
api_router.include_router(cart_router)
api_router.include_router(order_router)
api_router.include_router(payment_router)
api_router.include_router(conversations_router)



