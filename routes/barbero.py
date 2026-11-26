from flask import Blueprint, render_template, redirect, url_for, session, request, flash
from db import Session, Usuario, Barbero, Reserva
from decoradores import login_required
from datetime import date, datetime
from sqlalchemy.exc import SQLAlchemyError

bp_barbero = Blueprint("barbero", __name__, url_prefix="/barbero")


@bp_barbero.route("/mi_agenda")
@login_required
def mi_agenda():

    db_session = Session()

    try:
        # Obtenemos el usuario que inicio sesion
        id_usuario = session["usuario"]

        usuario = db_session.query(Usuario).filter_by(id_usuario=id_usuario).first()

        # Verificamos que el usuario exista y tenga un rol habilitado
        if usuario is None or usuario.rol not in ["barbero", "admin"]:
            flash("No tenés permisos para acceder a esta sección.", "warning")
            return redirect(url_for("inicio"))

        # Buscamos el registro de barbero asociado al usuario
        barbero = db_session.query(Barbero).filter_by(fk_id_usuario=id_usuario).first()

        if barbero is None:
            flash("No tenés un perfil de barbero registrado.", "warning")
            return redirect(url_for("inicio"))

        # Consultamos las reservas pendientes del barbero
        reservas_actuales = (
            db_session.query(Reserva)
            .filter(
                Reserva.fk_id_barbero == barbero.id_barbero,
                Reserva.estado == "pendiente",
                Reserva.fecha >= date.today(),
            )
            .order_by(Reserva.fecha.asc(), Reserva.hora.asc())
            .all()
        )

        # Consultamos el historial de reservas
        historial_reservas = (
            db_session.query(Reserva)
            .filter(
                Reserva.fk_id_barbero == barbero.id_barbero,
                Reserva.estado.in_(["completada", "ausente", "cancelada"]),
            )
            .order_by(Reserva.fecha.desc(), Reserva.hora.desc())
            .all()
        )

        return render_template(
            "agenda_barbero.html",
            reservas_actuales=reservas_actuales,
            historial_reservas=historial_reservas,
        )

    except SQLAlchemyError:
        flash("No se pudo cargar tu agenda. Intentá nuevamente.", "danger")
        return redirect(url_for("inicio"))
    finally:
        db_session.close()


@bp_barbero.route("/reservas/<int:id_reserva>/cambiar_estado", methods=["POST"])
@login_required
def cambiar_estado_reserva(id_reserva):

    db_session = Session()
    ahora = datetime.now()

    try:
        # Obtenemos el usuario que inicio sesion
        id_usuario = session["usuario"]

        usuario = db_session.query(Usuario).filter_by(id_usuario=id_usuario).first()

        # Verificamos los permisos del usuario
        if usuario is None or usuario.rol not in ["barbero", "admin"]:
            flash("No tenés permisos para realizar esta operación.", "warning")
            return redirect(url_for("inicio"))

        # Buscamos el perfil de barbero asociado
        barbero = db_session.query(Barbero).filter_by(fk_id_usuario=id_usuario).first()

        if barbero is None:
            flash("No se encontró tu perfil de barbero.", "warning")
            return redirect(url_for("inicio"))

        # Obtenemos el nuevo estado enviado desde el formulario
        nuevo_estado = request.form.get("nuevo_estado")

        if nuevo_estado not in ["completada", "ausente"]:
            flash("El estado solicitado no es válido.", "warning")
            return redirect(url_for("barbero.mi_agenda"))

        # Buscamos la reserva verificando que pertenezca al barbero
        reserva = (
            db_session.query(Reserva)
            .filter_by(
                id_reserva=id_reserva,
                fk_id_barbero=barbero.id_barbero,
            )
            .first()
        )

        if reserva is None:
            flash("No se encontró la reserva solicitada.", "warning")
            return redirect(url_for("barbero.mi_agenda"))

        # No permitimos modificar reservas canceladas
        if reserva.estado == "cancelada":
            flash("No podés modificar una reserva cancelada.", "warning")
            return redirect(url_for("barbero.mi_agenda"))

        # Combinamos la fecha y hora de la reserva
        fecha_hora_reserva = datetime.combine(reserva.fecha, reserva.hora)

        # Verificamos que el turno ya haya pasado
        if fecha_hora_reserva > ahora:
            flash("No podés modificar una reserva que todavía no ocurrió.", "warning")
            return redirect(url_for("barbero.mi_agenda"))

        # Guardamos el estado anterior
        estado_anterior = reserva.estado
        # Actualizamos el estado
        reserva.estado = nuevo_estado
        db_session.commit()
        flash(f"Estado actualizado: {estado_anterior} → {nuevo_estado}.", "success")

        return redirect(url_for("barbero.mi_agenda"))

    except SQLAlchemyError:
        db_session.rollback()
        flash("Ocurrió un error al actualizar la reserva.", "danger")
        return redirect(url_for("barbero.mi_agenda"))

    finally:
        db_session.close()
