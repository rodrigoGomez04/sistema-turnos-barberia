from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    session,
    request,
    flash,
    jsonify,
)
from db import Usuario, Barbero, Session, Reserva
from decoradores import login_required
from datetime import time, timedelta, datetime, date
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from services.feriados import es_feriado

bp_reserva = Blueprint("reserva", __name__, url_prefix="/reservas")


@bp_reserva.route("/reserva")
@login_required
def reservar_turno():

    db_session = Session()
    try:
        barberos_disponibles = db_session.query(Barbero).filter_by(estado=True).all()

        return render_template("reservar_turno.html", barberos=barberos_disponibles)

    except SQLAlchemyError:
        flash("No se pudo cargar la lista de barberos.", "danger")
        return redirect(url_for("cliente.mis_turnos"))
    finally:
        db_session.close()


@bp_reserva.route("/horarios_disponibles", methods=["GET"])
@login_required
def horarios_disponibles():
    db_session = Session()
    try:
        # Obtenemos los datos enviados desde js
        id_barbero = request.args.get("id_barbero")
        fecha = request.args.get("fecha")

        # verificamos que no vengan vacios xd
        if not id_barbero or not fecha:
            return jsonify({"error": "Faltan datos para consultar los horarios"}), 400
        try:
            id_barbero = int(id_barbero)
            fecha = datetime.strptime(fecha, "%Y-%m-%d").date()

        except ValueError:
            return jsonify({"error": "Los datos ingresados no tienen un formato válido"}), 400

        # Armamos el horario disponible
        hora_inicio = time(10, 0)
        hora_fin = time(20, 0)
        horarios = []

        while hora_inicio < hora_fin:
            horarios.append(hora_inicio)

            # Agregamos 30 minutos al horario actual
            hora_inicio = (
                datetime.combine(date.today(), hora_inicio) + timedelta(minutes=30)
            ).time()

        # consultamos a la db las reservas existentes para ese barbero y la fecha
        reservas = (
            db_session.query(Reserva)
            .filter(Reserva.fk_id_barbero==id_barbero, Reserva.fecha==fecha, Reserva.estado != "cancelada")
            .all()
        )
        # Obtenemos solo las horas ocupadas
        horarios_ocupados = []
        for reserva in reservas:
            horarios_ocupados.append(reserva.hora)

        # Guardamos en una lista los horarios disponibles
        horarios_disponibles = []
        for hora in horarios:
            if hora not in horarios_ocupados:
                horarios_disponibles.append(hora)

        return jsonify(
            {
                "id_barbero": id_barbero,
                "fecha": fecha.strftime("%Y-%m-%d"),
                "horarios": [hora.strftime("%H:%M") for hora in horarios_disponibles],
            }
        )

    except SQLAlchemyError:
        db_session.rollback()
        return jsonify({"error":"No se pudieron consultar los horarios"}), 500
    
    finally:
        db_session.close()


@bp_reserva.route("/confirmar", methods=["POST"])
@login_required
def confirmar_turno():
    id_barbero = request.form.get("id_barbero")
    fecha = request.form.get("fecha")
    hora = request.form.get("hora")
    id_cliente = session["usuario"]

    # Validamos que los campos no estén vacíos
    if not id_barbero or not fecha or not hora:
        flash("Debés completar todos los campos", "warning")
        return redirect(url_for("reserva.reservar_turno"))

    # Convertimos los datos recibidos
    try:
        id_barbero = int(id_barbero)
        fecha = datetime.strptime(fecha, "%Y-%m-%d").date()
        hora = datetime.strptime(hora, "%H:%M").time()

    except ValueError:
        flash("Los datos ingresados no tienen un formato válido", "warning")
        return redirect(url_for("reserva.reservar_turno"))

    hora_inicio = time(10, 0)
    hora_fin = time(20, 0)

    db_session = Session()
    try:
        barbero = (
            db_session.query(Barbero)
            .filter_by(id_barbero=id_barbero, estado=True)
            .first()
        )

        # Verificamos que el barbero enviado desde el formulario exista
        if barbero is None:
            flash("El barbero no existe o no esta activo", "warning")
            return redirect(url_for("reserva.reservar_turno"))

        # Verificamos que la fecha no sea anterior a hoy
        if fecha < date.today():
            flash("La fecha seleccionada es anterior a hoy", "warning")
            return redirect(url_for("reserva.reservar_turno"))

        # Verificamos que el horario este dentro del horario de atencion
        if hora < hora_inicio or hora >= hora_fin:
            flash(
                "El horario seleccionado está fuera del horario de atención", "warning"
            )
            return redirect(url_for("reserva.reservar_turno"))

        # validamos que el horario enviado sea cada 30 minutos
        if hora.minute not in [0, 30] or hora.second != 0:
            flash("El horario seleccionado no es válido", "warning")
            return redirect(url_for("reserva.reservar_turno"))

        # validamos que los horarios no sean anteriores al horario actual si al reserva es del mismo dia
        ahora = datetime.now()
        fecha_hora_reserva = datetime.combine(fecha, hora)

        if fecha_hora_reserva <= ahora:
            flash("No podés reservar un horario que ya pasó", "warning")
            return redirect(url_for("reserva.reservar_turno"))

        # Verificamos que la reserva no sea un domingo
        if fecha.weekday() == 6:
            flash("La barbería permanece cerrada los domingos", "warning")
            return redirect(url_for("reserva.reservar_turno"))

        # verificamos que no sea feriado
        resultado_feriado = es_feriado(fecha)
        if resultado_feriado is None:
            flash("No se puede consultar el calendario de feriados. Intenta nuevamente.", "warning")
            return redirect(url_for('reserva.reservar_turno'))

        if resultado_feriado:
            flash("La barberia se encuentra cerrada los dias feriados", "warning")
            return redirect(url_for('reserva.reservar_turno'))

        # consultamos las reservas existentes en la db
        reserva_existente = (
            db_session.query(Reserva)
            .filter(Reserva.fk_id_barbero==id_barbero, Reserva.fecha==fecha, Reserva.hora==hora, Reserva.estado != "cancelada")
            .first()
        )

        # Verficamos que la nueva reserva no exista
        if reserva_existente:
            flash("El horario seleccionado no se encuentra disponible", "warning")
            return redirect(url_for("reserva.reservar_turno"))

        # Si los datos son correctos y la reserva no existe en la db. Guardamos la nueva reserva
        nueva_reserva = Reserva(
            fecha=fecha,
            hora=hora,
            estado="pendiente",
            fk_id_cliente=id_cliente,
            fk_id_barbero=id_barbero,
        )
        try:
            db_session.add(nueva_reserva)
            db_session.commit()

        except IntegrityError:
            db_session.rollback()
            flash("El horario ya fue reservado. Elegí otro horario.", "warning")
            return redirect(url_for("reserva.reservar_turno"))

        flash("¡Reserva confirmada correctamente!", "success")

    except SQLAlchemyError:
        db_session.rollback()
        flash("Ocurrió un error al procesar la reserva. Intentá nuevamente.", "danger")
        return redirect(url_for("reserva.reservar_turno"))
    
    finally:
        db_session.close()

    return redirect(url_for("cliente.mis_turnos"))
