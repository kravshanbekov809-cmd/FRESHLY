from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.database import Base, engine, get_db
from app.models import Product, Order, OrderItem
from app.schemas import OrderCreate
from app.routers.products import router as products_router

Base.metadata.create_all(bind=engine)
app = FastAPI(title="FRESHLY API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
app.include_router(products_router)

@app.get("/")
def home():
    return {"message": "FRESHLY API is running"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/orders/")
def create_order(data: OrderCreate, db: Session = Depends(get_db)):
    if not data.items:
        raise HTTPException(400, "Корзина пуста")
    ids = [item.product_id for item in data.items]
    if len(ids) != len(set(ids)):
        raise HTTPException(400, "Повторяющиеся товары в заказе")

    order = Order(customer_name=data.customer_name, phone=data.phone,
                  address=data.address, total=0)
    try:
        db.add(order)
        db.flush()
        total = 0
        for item in data.items:
            product = db.query(Product).filter(
                Product.id == item.product_id, Product.is_active == 1
            ).with_for_update().first()
            if not product:
                raise HTTPException(404, "Товар не найден")
            if product.stock < item.quantity:
                raise HTTPException(400, f"Недостаточно товара: {product.name}")
            product.stock -= item.quantity
            total += product.price * item.quantity
            db.add(OrderItem(order_id=order.id, product_id=product.id,
                             quantity=item.quantity, price=product.price))
        order.total = total
        db.commit()
        db.refresh(order)
        return {"message": "Заказ создан", "order_id": order.id,
                "total": order.total, "status": order.status}
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(500, "Не удалось сохранить заказ")

@app.post("/api/dev/seed")
def seed_products(db: Session = Depends(get_db)):
    if db.query(Product).count():
        return {"message": "Тестовые товары уже добавлены"}
    products = [
        ("Красные яблоки", "Фрукты", 18000, "https://images.unsplash.com/photo-1560806887-1e4cd0b6cbd6?w=600", "Свежие и сочные яблоки", 100),
        ("Бананы", "Фрукты", 22000, "https://images.unsplash.com/photo-1571771894821-ce9b6c11b08e?w=600", "Спелые бананы", 100),
        ("Молоко", "Молочные продукты", 14000, "https://images.unsplash.com/photo-1563636619-e9143da7973b?w=600", "Молоко, 1 литр", 100),
        ("Помидоры", "Овощи", 16000, "https://images.unsplash.com/photo-1546094096-0df4bcaaa337?w=600", "Свежие помидоры", 100),
        ("Авокадо", "Овощи", 25000, "https://images.unsplash.com/photo-1523049673857-eb18f1d7b578?w=600", "Спелый авокадо", 50),
        ("Апельсины", "Фрукты", 20000, "https://images.unsplash.com/photo-1547514701-42782101795e?w=600", "Сочные апельсины", 100),
    ]
    db.add_all([Product(name=n, category=c, price=p, image=i, description=d, stock=s)
                for n,c,p,i,d,s in products])
    db.commit()
    return {"message": "Тестовые товары добавлены", "count": len(products)}
