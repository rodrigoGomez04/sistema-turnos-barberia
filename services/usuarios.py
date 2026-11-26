from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from db import Usuario, Session, Barbero
from werkzeug.security import check_password_hash, generate_password_hash
import re
import os
from datetime import date


def registrar_usuario(datos):
    password = datos["password"]
    confirmar_password = datos["confirmar_password"]

    if password != confirmar_password:
        return False, "Las contraseñas no coinciden"

    if len(password) < 8:
        return False, "La contraseña debe tener al menos 8 caracteres"

    nombre = datos["nombre"]
    apellido = datos["apellido"]
    dni = datos["dni"]
    telefono = datos["telefono"]
    email = datos["email"]

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return False, "El mail ingresado no es válido."

    db_session = Session()

    try:
        # Verificamos que el email o el dni no exista en la db
        usuario = (
            db_session.query(Usuario)
            .filter(or_(Usuario.email == email, Usuario.dni == dni))
            .first()
        )
        if usuario is not None:
            return False, "El email o DNI ingresado ya se encuentra registrado"

        nuevo_usuario = Usuario(
            nombre=nombre,
            apellido=apellido,
            dni=dni,
            telefono=telefono,
            email=email,
            password_hash=generate_password_hash(password),
            rol="cliente",
        )

        db_session.add(nuevo_usuario)
        db_session.commit()

        return True, "Usuario registrado correctamente"

    except IntegrityError:
        db_session.rollback()
        return False, "El email o DNI ingresado ya se encuentra registrado"

    except SQLAlchemyError:
        db_session.rollback()
        return False, "Ocurrió un error al registrar el usuario."

    finally:
        db_session.close()


def crear_admin_inicial():
    nombre = os.getenv("ADMIN_NOMBRE")
    apellido = os.getenv("ADMIN_APELLIDO")
    dni = os.getenv("ADMIN_DNI")
    telefono = os.getenv("ADMIN_TELEFONO")
    email = os.getenv("ADMIN_EMAIL")
    password = os.getenv("ADMIN_PASSWORD")

    if (
        not nombre
        or not apellido
        or not dni
        or not telefono
        or not email
        or not password
    ):
        return False, "Faltan datos para crear el administrador inicial."

    db_session = Session()

    try:
        admin = db_session.query(Usuario).filter_by(email=email).first()

        if admin is not None:
            return True, "El administrador ya existe."

        nuevo_admin = Usuario(
            nombre=nombre,
            apellido=apellido,
            dni=dni,
            telefono=telefono,
            email=email,
            password_hash=generate_password_hash(password),
            rol="admin",
        )

        db_session.add(nuevo_admin)
        db_session.commit()
        
        # Tambien le asignamos el rol Barbero
        nuevo_barbero = Barbero(
            fecha_inicio=date.today(),
            estado=True,
            usuario=nuevo_admin
        )

        db_session.add(nuevo_barbero)
        db_session.commit()

        return True, "Administrador y perfil de barbero creados correctamente."

    except IntegrityError:
        db_session.rollback()
        return False, "No se pudo crear el administrador: el DNI o email ya existe."

    except SQLAlchemyError:
        db_session.rollback()
        return False, "Ocurrió un error al crear el administrador."

    finally:
        db_session.close()
