"""Модели данных для работы с базой данных"""
from sqlalchemy import Column, Text, DECIMAL, Integer, BigInteger, DateTime, Index
from sqlalchemy.dialects.postgresql import TIMESTAMP
from datetime import datetime
from app.db.database import Base


class Car(Base):
    """Модель для таблицы cars"""
    __tablename__ = "cars"
    
    url = Column(Text, nullable=False, primary_key=True)
    title = Column(Text, nullable=True)
    price_usd = Column(DECIMAL, nullable=True)
    odometer = Column(Integer, nullable=True)
    username = Column(Text, nullable=True)
    phone_number = Column(BigInteger, nullable=True)  # Храним номер телефона как число (BigInteger для больших номеров)
    image_url = Column(Text, nullable=True)
    images_count = Column(Integer, nullable=True)
    car_number = Column(Text, nullable=True)
    car_vin = Column(Text, nullable=True)
    datetime_found = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow)
    
    # Индексы для оптимизации запросов
    __table_args__ = (
        Index('idx_car_vin', 'car_vin'),
        Index('idx_datetime_found', 'datetime_found'),
        Index('idx_car_number', 'car_number'),
    )
    
    def __repr__(self):
        return f"<Car(url='{self.url}', title='{self.title}', price_usd={self.price_usd})>"
    
    def to_dict(self):
        """Преобразует объект в словарь"""
        return {
            "url": self.url,
            "title": self.title,
            "price_usd": float(self.price_usd) if self.price_usd else None,
            "odometer": self.odometer,
            "username": self.username,
            "phone_number": self.phone_number,
            "image_url": self.image_url,
            "images_count": self.images_count,
            "car_number": self.car_number,
            "car_vin": self.car_vin,
            "datetime_found": self.datetime_found.isoformat() if self.datetime_found else None,
        }
