from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Product

router = APIRouter(prefix="/api/products", tags=["Products"])

@router.get("/")
def get_products(db: Session = Depends(get_db)):
    products = db.query(Product).filter(Product.is_active == 1).all()
    return [{
        "id": p.id, "name": p.name, "category": p.category,
        "price": p.price, "image": p.image,
        "description": p.description, "stock": p.stock
    } for p in products]
