from flask import Blueprint, render_template, session, redirect, url_for, flash, request
from db import Session, Reserva, Usuario
from decoradores import login_required
from datetime import date, datetime
from sqlalchemy.exc import SQLAlchemyError

bp_cliente = Blueprint("cliente", __name__, url_prefix="/cliente")


@bp_cliente.route("/mis_turnos")
@login_required
def mis_turnos():

    db_session = Session()

    try:
        # Obtenemos el ID del usuario que inicio sesion
        id_cliente = session["usuario"]

        # Consultamos los proximos turnos pendientes del cliente
        turnos_actuales = (
            db_session.query(Reserva)
            .filter(
                Reserva.fk_id_cliente == id_cliente,
                Reserva.estado == "pendiente",
                Reserva.fecha >= date.today(),
            )
            .order_by(Reserva.fecha.asc(), Reserva.hora.asc())
            .all()
        )

        # Consultamos el historial de turnos del cliente
        historial_turnos = (
            db_session.query(Reserva)
            .filter(
                Reserva.fk_id_cliente == id_cliente,
                Reserva.estado.in_(["completada", "ausente", "cancelada"]),
            )
            .order_by(Reserva.fecha.desc(), Reserva.hora.desc())
            .all()
        )

        return render_template(
            "mis_turnos.html",
            turnos_actuales=turnos_actuales,
            historial_turnos=historial_turnos,
        )
    except SQLAlchemyError:
        flash("Ocurrió un error al consultar tus turnos.", "danger")
        return redirect(url_for("inicio"))
    finally:
        db_session.close()

@bp_cliente.route("/mis_turnos/<int:id_reserva>/cancelar", methods=["POST"])
@login_required
def cancelar_turno(id_reserva):
    
    db_session = Session()
    ahora = datetime.now()

    try:
        # Obtenemos el ID del usuario que inicio sesion
        id_usuario = session["usuario"]

        # Buscamos la reserva
        reserva = db_session.query(Reserva).filter_by(id_reserva = id_reserva, fk_id_cliente = id_usuario).first()

        # Obtenemos la cancelacion enviada desde el formulario
        accion = request.form.get("cancelar_turno")

        # Validamos que la reserva exista
        if reserva is None:
            flash("La reserva que intenta cancelar no existe", "warning")
            return redirect(url_for('cliente.mis_turnos'))
        
        # Validamos la accion recibida sea la correcta
        if accion != "cancelar":
            flash("Acción no valida.", "warning")
            return redirect(url_for('cliente.mis_turnos')) 

        # verificamos que la reserva se encuentre pendiente
        if reserva.estado != "pendiente":
            flash("No se puede cancelar esta reserva", "warning")
            return redirect(url_for("cliente.mis_turnos"))

        # Combinamos la fecha y hora de la reserva
        fecha_hora_reserva = datetime.combine(reserva.fecha, reserva.hora)

        # Validamos que la reserva no sea anterior a la fecha
        if fecha_hora_reserva < ahora:
            flash("No podés cancelar una reserva que ya pasó", "warning")
            return redirect(url_for("cliente.mis_turnos"))

        # Actualizamos el estado de la reserva
        reserva.estado = "cancelada"
        db_session.commit()

        flash("Reserva cancelada correctamente", "success")
        return redirect(url_for('cliente.mis_turnos'))

    except SQLAlchemyError:
        db_session.rollback()
        flash("Ocurrió un error al cancelar el turno.", "danger")
        return redirect(url_for("cliente.mis_turnos"))

    finally:
        db_session.close()