from fastapi import FastAPI, Response


from app.api.v1.endpoints.auth import router
from app.api.v1.endpoints.user import user_route
from app.api.v1.endpoints.products import product_rout
from app.api.v1.endpoints.categories import category_router
from app.api.v1.endpoints.product_variant import product_variant_router
from app.api.v1.endpoints.product_image import image_router
from app.api.v1.endpoints.cart import cart_router
from app.core import exception_handler
from app.core import exceptions



app = FastAPI(title="E-Commerce Backend", version='1.0.0')

app.add_exception_handler(exceptions.AppException, exception_handler.app_exception_handler)
app.add_exception_handler(exceptions.AuthenticationException, exception_handler.user_authentication_handler)
app.add_exception_handler(exceptions.AuthorizationException, exception_handler.user_authorization_handler)
app.add_exception_handler(exceptions.UserNotFoundException, exception_handler.user_not_found_handler)
app.add_exception_handler(exceptions.ProductNotFoundException, exception_handler.product_not_found_handler)
app.add_exception_handler(exceptions.CategoryNotFoundException, exception_handler.category_not_found_handler)
app.add_exception_handler(exceptions.CartNotFoundException, exception_handler.cart_not_found_handler)
app.add_exception_handler(exceptions.OrderNotFoundException, exception_handler.order_not_found_handler)
app.add_exception_handler(exceptions.PaymentException, exception_handler.payment_handler)
app.add_exception_handler(exceptions.InsufficientStockException, exception_handler.insufficient_stock_handler)

app.include_router(router=router, prefix="/Auth", tags=['auth'])
app.include_router(router=user_route, prefix="/profile", tags=["Profile"])
app.include_router(router=product_rout, prefix="/Products", tags=["Products"])
app.include_router(router=category_router, prefix="/Categories", tags=["Categories"])
app.include_router(router=product_variant_router, prefix="/Product-Variant", tags=["Product-Variant"])
app.include_router(router=image_router, prefix="/Product-Images", tags=["Product-Images"])
app.include_router(router=cart_router, prefix="/Cart", tags=["Cart"])

# @app.get("/")
# def root():
#     return {"message": "E-commerce Api is running"}


@app.get("/set-cookies")
def set_cookies(response: Response):
    response.set_cookie(
        key="user_session",
        value="your_session_id",
        httponly=True,
        secure=True,
        samesite="lax"
    )

    return {"message": "Cookie has been set successfully."}





# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)




