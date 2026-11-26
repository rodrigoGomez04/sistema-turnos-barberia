const botonesBarbero = document.querySelectorAll(".btn-barbero");
const inputBarbero = document.getElementById("id_barbero");
const selectHorario = document.getElementById("horario");

botonesBarbero.forEach(boton => {

    boton.addEventListener("click", () => {
        inputBarbero.value = boton.value;
        inputFecha.disabled = false;

        // Restablecemos los botones
        botonesBarbero.forEach(btn => {
            btn.classList.remove("btn-primary");
            btn.classList.add("btn-outline-primary");
            btn.textContent = "Seleccionar";
        })

        // Marcamos el seleccionado
        boton.classList.remove("btn-outline-primary");
        boton.classList.add("btn-primary");
        boton.textContent = "Seleccionado";

    })

}
)

const inputFecha = document.getElementById("fecha");

inputFecha.addEventListener("change", () => {

    const id_barbero = inputBarbero.value;
    const fecha = inputFecha.value;
    const url = inputFecha.dataset.url;

    // Validamos que exista un barbero y una fecha
    if (!id_barbero || !fecha) {
        return;
    }

    // Construimos los parametros
    const parametros = new URLSearchParams({
        id_barbero: id_barbero,
        fecha: fecha
    })

    // Realizamos la peticion
    fetch(`${url}?${parametros}`)
        .then(response => response.json())
        .then(datos => {

            // limpiamos opciones anterirores
            selectHorario.innerHTML = "";
            selectHorario.innerHTML = '<option value="" selected disabled>Elegí un horario...</option>';

            // console.log(datos)
            datos.horarios.forEach(horario => {



                // creamos el elemento
                const opcion = document.createElement("option");

                opcion.value = horario;
                opcion.textContent = horario;

                selectHorario.appendChild(opcion);

            })

        })



});

