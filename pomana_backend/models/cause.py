from sqlalchemy import Column, Integer, String, Float

from ..core.database import Base


class Cause(Base):
    __tablename__ = "causes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    short_description = Column(String, nullable=False)
    long_description = Column(String, nullable=False)
    image_url = Column(String, nullable=False)
    raised = Column(Float, default=0)
    target = Column(Float, nullable=False)

