# @cart_router.post("/api/v1/endpoints/cart/add")
# def add_item_to_cart(item_id: int, quantity: int, db: Session = Depends(get_db)):
#     try:
#         cart_item = crud_cart.add_item_to_cart(db=db, item_id=item_id, quantity=quantity)
#         if not cart_item:
#             ex.CartNotFoundException("Failed to add item to cart.")

#         return cart_item
#     except Exception as e:
#         raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

# # Get the all items of carts 
# @cart_router.get("/api/v1/endpoints/cart/get/all-items/{user_id}")
# def get_all_cart_items(user_id: int, db: Session = Depends(get_db)):
#     try:
#         cart_items = crud_cart.get_all_cart_items(db=db, user_id=user_id)

#         if not cart_items:
#             ex.CartNotFoundException("No items added to the cart yet.")

#         return cart_items
#     except Exception as e:
#         raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

# @cart_router.delete("/api/v1/endpoints/cart/remove/{item_id}")
# def remove_item_from_cart(item_id: int, db: Session = Depends(get_db)):
#     try:
#         removed_item = crud_cart.remove_item_from_cart(db=db, item_id=item_id)

#         if not removed_item:
#             ex.CartNotFoundException("Item not found in the cart.")

#         if db.get(Cart, item_id) is not None:
#             return {"status": "Failed", "message": "Item removed from the cart Failed."}

#         return {"status": "Success", "message": "Item deleted from cart successfully."}
#     except Exception as e:
#         raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

    