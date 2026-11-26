from flask import Blueprint, render_template, redirect, url_for, session, flash, request
from db import Usuario, Session, Barbero, Reserva
from datetime import date
from services.usuarios import registrar_usuario
from decoradores import admin_required
from sqlalchemy.exc import SQLAlchemyError

bp_admin = Blueprint("admin", __name__, url_prefix="/admin")


@bp_admin.route("/usuarios")
@admin_required
def listado_usuarios():

    db_session = Session()

    try:
        usuario = db_session.query(Usuario).all()
        return render_template("listado_usuarios.html", usuarios=usuario)
    except SQLAlchemyError:
        flash("No se pudo cargar el listado de usuarios.", "danger")
        return redirect(url_for("cliente.mis_turnos"))
    finally:
        db_session.close()
    
@bp_admin.route("/usuarios/<int:id_usuario>/cambiar_rol", methods=["POST"])
@admin_required
def promover_usuario(id_usuario):
    db_session = Session()

    try:
        nuevo_rol = request.form.get("nuevo_rol")

        # Validamos que el usuario que nos llega corresponda
        if nuevo_rol not in ["admin", "barbero", "cliente"]:
            flash("Solicitud incorrecta. Intente nuevamente")
            return redirect(url_for("admin.listado_usuarios"))

        usuario = db_session.query(Usuario).filter_by(id_usuario=id_usuario).first()

        # Validamos que el usuario que queremos modificar exista
        if usuario is None:
            flash("Usuario no encontrado.")
            return redirect(url_for("admin.listado_usuarios"))

        # Validamos que el administrador no se quite sus propios privilegios
        if session["usuario"] == id_usuario and nuevo_rol != "admin":
            flash("No podes quitarte el rol de admin")
            return redirect(url_for("admin.listado_usuarios"))

        if nuevo_rol == "barbero":
            # Verificamos si ya existe un barbero registrado para este usuario
            if usuario.barbero is None:
                nuevo_barbero = Barbero(fecha_inicio=date.today(), usuario=usuario)
                db_session.add(nuevo_barbero)
            else:
                usuario.barbero.estado = True
        elif nuevo_rol == "cliente" and usuario.barbero is not None:
            usuario.barbero.estado = False

        usuario.rol = nuevo_rol
        db_session.commit()
        
        flash("Rol actualizado correctamente.")
        return redirect(url_for("admin.listado_usuarios"))
    
    except SQLAlchemyError:
        db_session.rollback()
        flash("Ocurrió un error al modificar el rol del usuario.", "danger")
        return redirect(url_for("admin.listado_usuarios"))
    finally:
        db_session.close()


@bp_admin.route("/registro_admin", methods=["POST", "GET"])
@admin_required
def registro_admin():

    if request.method == "POST":
        datos = {
            "nombre": request.form["nombre"],
            "apellido": request.form["apellido"],
            "dni": request.form["dni"].strip(),
            "telefono": request.form["telefono"],
            "email": request.form["email"].strip().lower(),
            "password": request.form["password"],
            "confirmar_password": request.form["confirmar_password"],
        }

        resultado, mensaje = registrar_usuario(datos)

        if resultado:
            flash(mensaje, "success")
            return redirect(url_for("admin.listado_usuarios"))

        else:
            flash(mensaje, "danger")
            return render_template("registro_admin.html", datos=datos)

    return render_template("registro_admin.html", datos={})


@bp_admin.route("/barberos/<int:id_barbero>/cambiar_estado", methods=["POST"])
@admin_required
def cambiar_estado_barbero(id_barbero):
    db_session = Session()

    try:
        # Buscamos al barbero por su identificador
        barbero = (
            db_session.query(Barbero)
            .filter_by(id_barbero=id_barbero)
            .first()
        )

        # Verificamos que exista
        if barbero is None:
            flash("No se encontró el barbero.", "danger")
            return redirect(url_for("admin.listado_usuarios"))

        # verificamos que sea barbero o admin el usario
        if barbero.usuario.rol not in ["barbero", "admin"]:
            flash("El usuario no tiene un rol habilitado para trabajar como barbero.", "warning")
            return redirect(url_for("admin.listado_usuarios"))

        # invertimos el estado en la db
        barbero.estado = not barbero.estado

        # Guardamos los cambios
        db_session.commit()

        if barbero.estado:
            flash("Agenda habilitada correctamente.", "success")
        else:
            flash("Agenda bloqueada correctamente.", "success")

        return redirect(url_for("admin.listado_usuarios"))
    except SQLAlchemyError:
        db_session.rollback()
        flash("Ocurrió un error al modificar la agenda.", "danger")
        return redirect(url_for("admin.listado_usuarios"))

    finally:
        db_session.close()

@bp_admin.route("/barberos/<int:id_barbero>/cancelar_agenda", methods=["POST"])
@admin_required
def cancelar_agenda_barbero(id_barbero):
    db_session = Session()

    try:
        # Obtenemos la fecha enviada desde el formulario
        fecha_agenda = request.form.get("fecha")

        if not fecha_agenda:
            flash("Debe seleccionar una fecha.", "warning")
            return redirect(url_for("admin.listado_usuarios"))

        # Convertimos el texto recibido a un objeto date
        fecha_agenda = date.fromisoformat(fecha_agenda)

        # Buscamos al barbero
        barbero = (
            db_session.query(Barbero)
            .filter_by(id_barbero=id_barbero)
            .first()
        )

        if barbero is None:
            flash("No se encontró el barbero.", "danger")
            return redirect(url_for("admin.listado_usuarios"))

        if barbero.usuario.rol not in ["barbero", "admin"]:
            flash("El usuario no está habilitado para trabajar como barbero.", "warning")
            return redirect(url_for("admin.listado_usuarios"))

        # Buscamos las reservas pendientes de ese barbero y esa fecha
        reservas = (
            db_session.query(Reserva)
            .filter_by(
                fk_id_barbero=id_barbero,
                fecha=fecha_agenda,
                estado="pendiente"
            )
            .all()
        )

        if not reservas:
            flash("No hay turnos pendientes para cancelar en esa fecha.", "info")
            return redirect(url_for("admin.listado_usuarios"))

        # Cancelamos las reservas encontradas
        for reserva in reservas:
            reserva.estado = "cancelada"

        db_session.commit()

        flash(f"Se cancelaron {len(reservas)} turnos correctamente.", "success")

        return redirect(url_for("admin.listado_usuarios"))

    except ValueError:
        flash("La fecha ingresada no es válida.", "danger")
        return redirect(url_for("admin.listado_usuarios"))

    except SQLAlchemyError:
        db_session.rollback()
        flash("Ocurrió un error al cancelar la agenda.", "danger")
        return redirect(url_for("admin.listado_usuarios"))

    finally:
        db_session.close()