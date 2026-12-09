## All our future database models will inherit from this base class.
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
