from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from db import Usuario, Session
from werkzeug.security import check_password_hash
from services.usuarios import registrar_usuario
from decoradores import login_required
from extensiones import oauth
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

bp_auth = Blueprint("auth", __name__, url_prefix="/auth")


@bp_auth.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        db_session = Session()
        try:
            usuario = db_session.query(Usuario).filter_by(email=email).first()

            # Validamos si el usuario existe
            if usuario is None:
                flash("Email o contraseña incorrectos.", "danger")
                return redirect(url_for("auth.login"))

            # Validamos la contraseña
            if usuario.password_hash and check_password_hash(
                usuario.password_hash, password
            ):

                # Limpiamos cualquier dato previo a la sesion
                session.clear()

                session["usuario"] = usuario.id_usuario
                session["rol"] = usuario.rol

                return redirect(url_for("cliente.mis_turnos"))

            else:
                flash("Email o contraseña incorrectos.", "danger")

        except SQLAlchemyError:
            flash("Ocurrió un error al intentar iniciar sesión.", "danger")
            return redirect(url_for("auth.login"))

        finally:
            db_session.close()

    return render_template("login.html")


@bp_auth.route("/registro", methods=["GET", "POST"])
def registro():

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
            return redirect(url_for("auth.login"))

        else:
            flash(mensaje, "danger")
            return render_template("registro.html", datos=datos)

    return render_template("registro.html", datos={})


@bp_auth.route("/google")
def login_google():
    google = oauth.create_client("google")

    redireccion_url = url_for("auth.google_callback", _external=True)

    return google.authorize_redirect(redireccion_url)


@bp_auth.route("/google/callback")
def google_callback():

    google = oauth.create_client("google")

    token = google.authorize_access_token()
    datos_google = token["userinfo"]

    google_id = datos_google["sub"]
    email = datos_google["email"].strip().lower()
    email_verificado = datos_google.get("email_verified", False)

    # Verificamos que google haya validado el correo
    if not email_verificado:
        flash("No se pudo verificar tu correo de Google.", "danger")
        return redirect(url_for("auth.login"))

    db_session = Session()

    try:
        # Primero buscamos por el identificador de google
        usuario = db_session.query(Usuario).filter_by(google_id=google_id).first()

        # Si ya existe iniciamos sesion
        if usuario is not None:
            session.clear()
            session["usuario"] = usuario.id_usuario
            session["rol"] = usuario.rol

            return redirect(url_for("cliente.mis_turnos"))

        # Si no existe por google_id lo buscamos por email
        usuario = db_session.query(Usuario).filter_by(email=email).first()

        if usuario is not None:

            # Si ya esta vinculado a otra cuenta de google no lo modificamos
            if usuario.google_id is not None:
                flash(
                    "Esta cuenta ya está vinculada a otro usuario de Google.", "danger"
                )
                return redirect(url_for("auth.login"))

            # Vinculamos la cuenta existente con google
            usuario.google_id = google_id
            db_session.commit()

            session.clear()
            session["usuario"] = usuario.id_usuario
            session["rol"] = usuario.rol

            return redirect(url_for("cliente.mis_turnos"))

        # si no existe guardamos temporalmente sus datos para completar el registro
        session.clear()
        session["google_pendiente"] = {
            "google_id": google_id,
            "email": email,
            "nombre": datos_google.get("given_name", ""),
            "apellido": datos_google.get("family_name", ""),
        }

        return redirect(url_for("auth.completar_perfil_google"))

    except SQLAlchemyError:
        db_session.rollback()
        flash("Ocurrió un error al procesar el inicio de sesión con Google.", "danger")
        return redirect(url_for("auth.login"))

    finally:
        db_session.close()


@bp_auth.route("/google/completar-perfil", methods=["GET", "POST"])
def completar_perfil_google():

    # recuperamos los datos que guardamos en el callback
    datos_google = session.get("google_pendiente")

    # validamos que venga del inicio de google
    if datos_google is None:
        flash("Primero tenés que ingresar con Google.", "warning")
        return redirect(url_for("auth.login"))

    if request.method == "POST":

        dni = request.form.get("dni", "").strip()
        telefono = request.form.get("telefono", "").strip()

        # validamos que los campos no vengan vacios
        if not dni or not telefono:
            flash("Tenés que completar todos los campos.", "danger")
            return render_template("completar_perfil_google.html", datos=datos_google)

        db_session = Session()

        try:
            # verificamos que el dni no este registrado
            usuario_existente = db_session.query(Usuario).filter_by(dni=dni).first()

            if usuario_existente is not None:
                flash("El DNI ingresado ya se encuentra registrado.", "danger")
                return render_template(
                    "completar_perfil_google.html", datos=datos_google
                )

            # creamos el nuevo usuario
            nuevo_usuario = Usuario(
                nombre=datos_google["nombre"],
                apellido=datos_google["apellido"],
                dni=dni,
                telefono=telefono,
                email=datos_google["email"],
                google_id=datos_google["google_id"],
                password_hash=None,
                rol="cliente",
            )

            db_session.add(nuevo_usuario)
            db_session.commit()

            #  limpiamos los datos temporales y iniciamos la sesion
            session.clear()
            session["usuario"] = nuevo_usuario.id_usuario
            session["rol"] = nuevo_usuario.rol

            flash("Tu cuenta fue creada correctamente!", "success")
            return redirect(url_for("cliente.mis_turnos"))

        except IntegrityError:
            db_session.rollback()
            flash("El DNI o email ya se encuentra registrado.", "danger")
            return render_template("completar_perfil_google.html", datos=datos_google)

        except SQLAlchemyError:
            db_session.rollback()
            flash("Ocurrió un error al crear tu cuenta. Intentá nuevamente.", "danger")
            return render_template("completar_perfil_google.html", datos=datos_google)

        finally:
            db_session.close()

    return render_template("completar_perfil_google.html", datos=datos_google)


@bp_auth.route("/logout")
@login_required
def logout():
    session.clear()
    flash("Cerraste sesión correctamente.", "success")

    return redirect(url_for("auth.login"))
