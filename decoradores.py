# wraps → sirve para preservar información de la función original cuando la envolvemos con un decorador.
from functools import wraps
from flask import session, redirect, url_for, flash
from db import Session, Usuario
from sqlalchemy.exc import SQLAlchemyError


def login_required(funcion):

    @wraps(funcion)
    def wrapper(*args, **kwargs):

        if "usuario" not in session:
            flash("Debes iniciar sesión para acceder", "warning")
            return redirect(url_for("auth.login"))

        return funcion(*args, **kwargs)

    return wrapper


# Funcion para validar que haya un usuario logueado y que sea admin
def admin_required(funcion):

    @wraps(funcion)
    def wrapper(*args, **kwargs):

        # Validamos que exista un usuario logueado
        if "usuario" not in session:
            flash("Debes iniciar sesión para acceder", "warning")
            return redirect(url_for("auth.login"))

        db_session = Session()

        try:
            usuario = (
                db_session.query(Usuario)
                .filter_by(id_usuario=session["usuario"])
                .first()
            )

            # Validamos que exista el usuario en la DB
            if usuario is None:
                session.clear()
                flash("Tu sesión no es válida. Inicia sesión nuevamente", "warning")
                return redirect(url_for("auth.login"))

            # Validamos que el usuario sea admin
            if usuario.rol != "admin":
                flash("No tenes permisos para acceder", "warning")
                return redirect(url_for("cliente.mis_turnos"))

            return funcion(*args, **kwargs)
        except SQLAlchemyError:
            flash("Ocurrió un error al validar tus permisos.", "danger")
            return redirect(url_for("cliente.mis_turnos"))
        finally:
            db_session.close()

    return wrapper