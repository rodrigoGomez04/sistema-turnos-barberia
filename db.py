# Importamos las herramientas necesarias para configurar la conexion
import os
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    ForeignKey,
    Date,
    Boolean,
    Time,
    CheckConstraint,
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

# Guardamos la inicializacion de la db en una variable
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///barberia.db")
motorDB = create_engine(DATABASE_URL)

Base = declarative_base()
Session = sessionmaker(bind=motorDB)


class Usuario(Base):
    __tablename__ = "usuario"

    id_usuario = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(45), nullable=False)
    apellido = Column(String(45), nullable=False)
    dni = Column(String(45), unique=True, nullable=False)
    rol = Column(String(45), nullable=False, default="cliente")
    telefono = Column(String(45), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=True)
    google_id = Column(String(255), unique=True, nullable=True)
    fk_id_direccion = Column(
        Integer, ForeignKey("direccion.id_direccion"), nullable=True
    )

    direccion = relationship("Direccion", back_populates="usuarios")
    barbero = relationship("Barbero", back_populates="usuario", uselist=False)
    reservas = relationship("Reserva", back_populates="cliente")


class Barbero(Base):
    __tablename__ = "barbero"

    id_barbero = Column(Integer, primary_key=True, autoincrement=True)
    fecha_inicio = Column(Date, nullable=False)
    estado = Column(Boolean, nullable=False, default=True)
    fk_id_usuario = Column(
        Integer,
        ForeignKey("usuario.id_usuario"),
        unique=True,
        nullable=False,
    )

    usuario = relationship("Usuario", back_populates="barbero")
    reservas = relationship("Reserva", back_populates="barbero")


class Direccion(Base):
    __tablename__ = "direccion"

    id_direccion = Column(Integer, primary_key=True, autoincrement=True)
    calle = Column(String(45), nullable=False)
    altura = Column(String(45), nullable=False)
    barrio = Column(String(45), nullable=False)

    usuarios = relationship("Usuario", back_populates="direccion")


class Reserva(Base):
    __tablename__ = "reserva"

    __table_args__ = (
        CheckConstraint(
            "estado IN ('pendiente', 'completada', 'ausente', 'cancelada')",
            name="ck_reserva_estado",
        ),
    )

    id_reserva = Column(Integer, primary_key=True, autoincrement=True)
    fecha = Column(Date, nullable=False)
    hora = Column(Time, nullable=False)
    estado = Column(String(45), nullable=False, default="pendiente")
    fk_id_cliente = Column(Integer, ForeignKey("usuario.id_usuario"), nullable=False)
    fk_id_barbero = Column(Integer, ForeignKey("barbero.id_barbero"), nullable=False)

    cliente = relationship("Usuario", back_populates="reservas")
    barbero = relationship("Barbero", back_populates="reservas")


def crear_tablas():
    Base.metadata.create_all(motorDB)
