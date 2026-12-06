/* Pantalla de CAJA. Solo maneja la pantalla: las reglas (totales, descuentos, pagos, receta, stock) las decide el servidor
   en ventas/reglas.py y ventas/servicios.py. El carrito se guarda en el navegador para no perderlo si se recarga (P-25). */
(() => {
    const { urls, csrf, medicos } = window.CAJA;
    const $ = (s) => document.querySelector(s);
    const $$ = (s) => [...document.querySelectorAll(s)];
    const raiz = $('#caja');
    const CLAVE = 'farmacia_caja_v2';
    const dinero = (n) => (Math.round((Number(n) || 0) * 100) / 100).toFixed(2);
    const esc = (t) => String(t ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

    const vacio = () => ({ carrito: [], cliente: { nombre: 'Consumidor Final', nit: '0' }, documento: 'Ticket', metodo: 'Efectivo',
                           mixto: { Efectivo: '', QR: '', Tarjeta: '' }, recibido: '', descuento: '', motivo: '' });
    let estado;
    try { estado = { ...vacio(), ...JSON.parse(localStorage.getItem(CLAVE) || '{}') }; } catch { estado = vacio(); }
    const guardar = () => { try { localStorage.setItem(CLAVE, JSON.stringify(estado)); } catch { /* sin almacenamiento: sigue en memoria */ } };

    let categoria = '', ultimos = [], ocupado = false, temporizador = null;

    // ---- Buscar ----
    async function buscar() {
        const q = $('#buscar').value;
        $('#limpiar-busqueda').classList.toggle('hidden', !q);
        const params = new URLSearchParams({ q, cat: categoria, todos: $('#mostrar-todos').checked ? '1' : '' });
        try {
            const r = await fetch(`${urls.productos}?${params}`, { headers: { Accept: 'application/json' } });
            if (r.status === 401) return location.reload();
            const datos = await r.json();
            ultimos = datos.productos;
            pintarResultados(datos);
            return datos;
        } catch { $('#resultados').innerHTML = '<p class="text-center text-red-500 font-bold p-6">Sin conexión con el servidor. Revisa internet.</p>'; }
    }

    function tarjeta(p) {
        const sinStock = !p.servicio && p.stock <= 0;
        return `<div class="producto p-4 bg-white rounded-2xl border border-transparent hover:border-teal-400 shadow-sm cursor-pointer" data-id="${p.id}">
            <div class="flex justify-between items-start gap-4">
                <div class="flex-1 min-w-0">
                    <div class="font-bold text-lg leading-tight">${esc(p.nombre)}</div>
                    <div class="flex flex-wrap gap-2 mt-2">
                        ${p.compuestos ? `<span class="chip bg-purple-50 text-purple-700 border-purple-100"><i class="fas fa-flask"></i> ${esc(p.compuestos)}</span>` : ''}
                        ${p.servicio ? '<span class="chip bg-sky-50 text-sky-700 border-sky-100"><i class="fas fa-stethoscope"></i> Servicio</span>'
                                     : `<span class="chip ${p.stock > 0 ? 'bg-slate-100 text-slate-600 border-slate-200' : 'bg-red-50 text-red-600 border-red-100'}">📦 ${p.stock}</span>`}
                        ${p.receta || p.controlado ? `<span class="chip bg-amber-50 text-amber-700 border-amber-200"><i class="fas fa-prescription"></i> ${p.controlado ? 'Controlado' : 'Receta'}</span>` : ''}
                        ${!p.activo ? '<span class="chip bg-slate-50 text-slate-400 border-slate-200">Inactivo</span>' : ''}
                        ${sinStock && p.compuestos ? `<button class="alternativas chip bg-teal-50 text-teal-700 border-teal-200 hover:bg-teal-100" data-id="${p.id}"><i class="fas fa-shuffle"></i> Alternativas</button>` : ''}
                    </div>
                </div>
                <div class="text-right font-bold text-xl ${Number(p.precio) === 0 ? 'text-red-500' : 'text-blue-600'}">${Number(p.precio) === 0 ? 'S/P' : `<span class="text-xs text-slate-400">Bs</span>${p.precio}`}</div>
            </div></div>`;
    }

    function pintarResultados(datos) {
        const lista = datos.productos;
        $('#resultados').innerHTML = lista.length ? lista.map(tarjeta).join('')
            : `<div class="text-center text-slate-400 p-10"><i class="fas fa-magnifying-glass text-4xl mb-3 opacity-40"></i><p class="font-bold">No hay resultados</p>
               ${$('#mostrar-todos').checked ? '' : '<p class="text-sm">Prueba marcando «Mostrar también los inactivos».</p>'}</div>`;
    }

    $('#resultados').addEventListener('click', (e) => {
        const alt = e.target.closest('.alternativas');
        if (alt) { e.stopPropagation(); return mostrarAlternativas(alt.dataset.id); }
        const card = e.target.closest('.producto');
        if (card) agregar(ultimos.find((p) => String(p.id) === card.dataset.id));
    });

    $('#buscar').addEventListener('input', () => { clearTimeout(temporizador); temporizador = setTimeout(buscar, 150); });
    $('#buscar').addEventListener('keydown', async (e) => {
        if (e.key !== 'Enter') return;
        e.preventDefault();
        clearTimeout(temporizador);
        const datos = await buscar(); // P-23: un lector de barras escribe el código y manda Enter
        if (!datos) return;
        const elegido = datos.exacto || (datos.productos.length ? datos.productos[0] : null);
        if (elegido) { agregar(elegido); $('#buscar').value = ''; buscar(); }
    });
    $('#limpiar-busqueda').addEventListener('click', () => { $('#buscar').value = ''; buscar(); $('#buscar').focus(); });
    $('#mostrar-todos').addEventListener('change', buscar);
    $('#categorias').addEventListener('click', (e) => {
        const b = e.target.closest('.cat'); if (!b) return;
        categoria = categoria === b.dataset.cat ? '' : b.dataset.cat;
        $$('.cat').forEach((x) => { const activo = x.dataset.cat === categoria; x.classList.toggle('bg-teal-600', activo && categoria); x.classList.toggle('bg-slate-800', activo && !categoria);
            x.classList.toggle('text-white', activo); x.classList.toggle('bg-white', !activo); x.classList.toggle('text-slate-600', !activo); });
        buscar();
    });

    // ---- Carrito ----
    function agregar(p, cantidad = 1) {
        if (!p) return;
        const existente = estado.carrito.find((l) => l.producto_id === p.id);
        if (existente) existente.cantidad += cantidad;
        else estado.carrito.push({ clave: `p${p.id}`, producto_id: p.id, nombre: p.nombre, precio: p.precio, cantidad, stock: p.stock,
                                   servicio: p.servicio, receta: p.receta, controlado: p.controlado, medico_id: '' });
        pintar();
    }

    function cambiar(clave, delta) {
        const linea = estado.carrito.find((l) => l.clave === clave);
        if (!linea) return;
        linea.cantidad += delta;
        if (linea.cantidad <= 0) estado.carrito = estado.carrito.filter((l) => l.clave !== clave); // al llegar a 0 sale (P-05)
        pintar();
    }

    function subtotal() { return estado.carrito.reduce((a, l) => a + (Number(l.precio) || 0) * l.cantidad, 0); }
    function total() { return Math.max(0, subtotal() - (Number(estado.descuento) || 0)); }

    function pintar() {
        const c = $('#carrito');
        c.innerHTML = estado.carrito.length ? estado.carrito.map((l) => `
            <div class="bg-white p-3 rounded-2xl shadow-sm border border-slate-200 flex items-center gap-4" data-clave="${l.clave}">
                <div class="flex flex-col items-center gap-1">
                    <button class="mas w-8 h-8 text-teal-600 bg-teal-50 rounded-lg"><i class="fas fa-plus text-xs"></i></button>
                    <span class="font-bold text-lg w-8 text-center">${l.cantidad}</span>
                    <button class="menos w-8 h-8 text-red-400 bg-red-50 rounded-lg"><i class="fas fa-minus text-xs"></i></button>
                </div>
                <div class="flex-1 min-w-0">
                    <div class="font-bold">${esc(l.nombre)}</div>
                    ${!l.servicio && l.stock > 0 && l.cantidad > l.stock ? `<div class="text-xs font-bold text-red-500 mt-1"><i class="fas fa-triangle-exclamation"></i> Solo hay ${l.stock} en stock</div>` : ''}
                    ${l.receta || l.controlado ? `<div class="text-xs font-bold text-amber-600 mt-1"><i class="fas fa-prescription"></i> ${l.controlado ? 'Controlado: pide receta y CI' : 'Pide receta'}</div>` : ''}
                    ${l.servicio && medicos.length ? `<select class="medico mt-1 text-xs border rounded-lg px-2 py-1 bg-slate-50"><option value="">Médico (opcional)</option>
                        ${medicos.map((m) => `<option value="${m.id}" ${String(l.medico_id) === String(m.id) ? 'selected' : ''}>${esc(m.nombre)}</option>`).join('')}</select>` : ''}
                </div>
                <div class="flex flex-col items-end gap-1">
                    <div class="flex items-center gap-1"><span class="text-xs text-slate-400 font-bold">Bs</span>
                        <input type="number" step="0.5" min="0" class="precio w-24 text-right border-2 border-slate-200 rounded-lg px-2 py-1 font-bold text-lg focus:border-blue-500 outline-none" value="${l.precio}"></div>
                    <div class="text-xs text-slate-400">Sub: <strong>${dinero(l.precio * l.cantidad)}</strong></div>
                </div>
                <button class="quitar text-slate-300 hover:text-red-500 p-2"><i class="fas fa-trash-alt"></i></button>
            </div>`).join('') : '<div class="text-center text-slate-300 p-10"><i class="fas fa-basket-shopping text-5xl mb-3"></i><p class="font-bold">Carrito vacío</p></div>';
        $('#cliente-nombre').value = estado.cliente.nombre;
        $('#cliente-nit').value = estado.cliente.nit;
        $$('.doc').forEach((b) => b.className = `doc py-2 px-4 rounded-lg font-bold text-xs uppercase border ${b.dataset.doc === estado.documento ? 'bg-teal-600 text-white shadow-md' : 'bg-slate-50 text-slate-500'}`);
        $$('.metodo').forEach((b) => b.className = `metodo py-2 rounded-lg font-bold text-xs uppercase border ${b.dataset.metodo === estado.metodo ? 'bg-slate-800 text-white shadow-md' : 'bg-slate-50 text-slate-500'}`);
        $('#zona-efectivo').classList.toggle('hidden', estado.metodo !== 'Efectivo');
        $('#zona-mixto').classList.toggle('hidden', estado.metodo !== 'Mixto');
        $('#zona-descuento').classList.toggle('hidden', !estado.mostrarDescuento && !Number(estado.descuento));
        $('#descuento').value = estado.descuento; $('#descuento-motivo').value = estado.motivo; $('#recibido').value = estado.recibido;
        $$('.pago-mixto').forEach((i) => i.value = estado.mixto[i.dataset.pago] ?? '');
        const t = total();
        $('#total').textContent = dinero(t);
        $('#detalle-total').textContent = Number(estado.descuento) ? `Subtotal ${dinero(subtotal())} − descuento ${dinero(estado.descuento)}` : '';
        const recibido = Number(estado.recibido) || 0;
        $('#cambio').textContent = recibido > t ? dinero(recibido - t) : '0.00';
        $('#cambio').classList.toggle('text-red-500', recibido > 0 && recibido < t);
        $('#billetes').innerHTML = [t, 10, 20, 50, 100, 200].filter((v, i) => i === 0 ? v > 0 : v > t).slice(0, 5)
            .map((v, i) => `<button class="billete px-2 py-1 rounded-lg bg-slate-100 text-xs font-bold hover:bg-slate-200" data-v="${v}">${i === 0 ? 'Exacto' : v}</button>`).join('');
        const sumaMixto = Object.values(estado.mixto).reduce((a, v) => a + (Number(v) || 0), 0);
        $('#falta-mixto').textContent = estado.metodo === 'Mixto' ? (Math.abs(sumaMixto - t) < 0.005 ? '✓ Los pagos suman el total' : `Faltan Bs ${dinero(t - sumaMixto)}`) : '';
        $('#falta-mixto').className = `col-span-3 text-xs font-bold ${Math.abs(sumaMixto - t) < 0.005 ? 'text-emerald-600' : 'text-red-500'}`;
        guardar();
    }

    $('#carrito').addEventListener('click', (e) => {
        const fila = e.target.closest('[data-clave]'); if (!fila) return;
        if (e.target.closest('.mas')) cambiar(fila.dataset.clave, 1);
        else if (e.target.closest('.menos')) cambiar(fila.dataset.clave, -1);
        else if (e.target.closest('.quitar')) { estado.carrito = estado.carrito.filter((l) => l.clave !== fila.dataset.clave); pintar(); }
    });
    $('#carrito').addEventListener('change', (e) => {
        const fila = e.target.closest('[data-clave]'); if (!fila) return;
        const linea = estado.carrito.find((l) => l.clave === fila.dataset.clave);
        if (e.target.classList.contains('precio')) linea.precio = dinero(Math.max(0, Number(e.target.value) || 0));
        if (e.target.classList.contains('medico')) linea.medico_id = e.target.value;
        pintar();
    });

    $('#cliente-nombre').addEventListener('input', (e) => { estado.cliente.nombre = e.target.value; guardar(); });
    $('#cliente-nit').addEventListener('input', (e) => { estado.cliente.nit = e.target.value; guardar(); });
    $('#cliente-nit').addEventListener('change', async (e) => { // P-41: al escribir un NIT/CI conocido se completa el nombre
        try {
            const r = await fetch(`${urls.cliente}?nit=${encodeURIComponent(e.target.value)}`);
            const { cliente } = await r.json();
            if (cliente) { estado.cliente.nombre = cliente.nombre; pintar(); }
        } catch { /* sin conexión: se escribe a mano */ }
    });
    $('#documentos').addEventListener('click', (e) => { const b = e.target.closest('.doc'); if (b) { estado.documento = b.dataset.doc; pintar(); } });
    $('#metodos').addEventListener('click', (e) => { const b = e.target.closest('.metodo'); if (b) { estado.metodo = b.dataset.metodo; pintar(); } });
    $('#recibido').addEventListener('input', (e) => { estado.recibido = e.target.value; const pos = e.target.selectionStart; pintar(); $('#recibido').focus(); try { $('#recibido').setSelectionRange(pos, pos); } catch {} });
    $('#billetes').addEventListener('click', (e) => { const b = e.target.closest('.billete'); if (b) { estado.recibido = dinero(b.dataset.v); pintar(); } });
    $$('.pago-mixto').forEach((i) => i.addEventListener('change', () => { estado.mixto[i.dataset.pago] = i.value; pintar(); }));
    $('#btn-descuento').addEventListener('click', () => { estado.mostrarDescuento = !estado.mostrarDescuento; pintar(); if (estado.mostrarDescuento) $('#descuento').focus(); });
    $('#descuento').addEventListener('change', (e) => { estado.descuento = e.target.value; pintar(); });
    $('#descuento-motivo').addEventListener('input', (e) => { estado.motivo = e.target.value; guardar(); });
    $('#vaciar').addEventListener('click', () => { if (estado.carrito.length && confirm('¿Vaciar el carrito?')) { const doc = estado.documento; estado = { ...vacio(), documento: doc }; pintar(); } });

    // ---- Ventanas ----
    function modal(html) {
        $('#modal-caja').innerHTML = html;
        $('#modal').classList.remove('hidden'); $('#modal').classList.add('flex');
        const primero = $('#modal-caja').querySelector('input, select, button'); if (primero) primero.focus();
    }
    function cerrarModal() { $('#modal').classList.add('hidden'); $('#modal').classList.remove('flex'); $('#buscar').focus(); }
    $('#modal').addEventListener('click', (e) => { if (e.target.id === 'modal' || e.target.closest('.cerrar')) cerrarModal(); });

    function otroServicio() { // P-40: reemplaza al «COMODIN», obligando a escribir qué fue
        modal(`<form id="f-otro" class="p-6 space-y-4"><h3 class="text-2xl font-bold">Otro servicio</h3>
            <div><label class="etiqueta">¿Qué fue?</label><input name="nombre" required class="campo" placeholder="Ej: toma de presión"></div>
            <div><label class="etiqueta">Precio Bs</label><input name="precio" type="number" step="0.5" min="0" required class="campo"></div>
            <div class="flex gap-3 justify-end"><button type="button" class="cerrar boton b-gris">Cancelar</button><button class="boton b-primario">Agregar</button></div></form>`);
        $('#f-otro').addEventListener('submit', (e) => {
            e.preventDefault(); const f = new FormData(e.target);
            estado.carrito.push({ clave: `o${Date.now()}`, producto_id: null, nombre: f.get('nombre').trim(), precio: dinero(f.get('precio')), cantidad: 1,
                                  stock: 0, servicio: true, receta: false, controlado: false, medico_id: '' });
            cerrarModal(); pintar();
        });
    }
    $('#btn-otro').addEventListener('click', otroServicio);

    async function mostrarAlternativas(id) { // P-35
        const r = await fetch(urls.alternativas.replace('ID', id)); const { productos } = await r.json();
        modal(`<div class="p-6 space-y-3"><h3 class="text-xl font-bold">Con los mismos compuestos y con stock</h3>
            ${productos.length ? productos.map((p) => `<button class="usar-alt w-full text-left p-3 rounded-xl border hover:border-teal-400" data-id="${p.id}">
                <div class="font-bold">${esc(p.nombre)}</div><div class="text-xs text-slate-500">📦 ${p.stock} · Bs ${p.precio}</div></button>`).join('')
              : '<p class="text-slate-500">No hay alternativas con stock.</p>'}
            <div class="text-right"><button class="cerrar boton b-gris">Cerrar</button></div></div>`);
        $$('.usar-alt').forEach((b) => b.addEventListener('click', () => { agregar(productos.find((p) => String(p.id) === b.dataset.id)); cerrarModal(); }));
    }

    function pedirTurno() { // P-19: la caja se abre con el monto inicial
        return new Promise((resolve) => {
            modal(`<form id="f-turno" class="p-6 space-y-4"><h3 class="text-2xl font-bold">Abrir la caja</h3><p class="text-sm text-slate-500">¿Con cuánto efectivo empiezas el turno?</p>
                <input name="monto" type="number" step="0.5" min="0" required class="campo text-2xl font-bold text-center" value="0">
                <p class="text-red-500 text-sm font-bold" id="error-turno"></p>
                <div class="flex gap-3 justify-end"><button type="button" class="cerrar boton b-gris">Ahora no</button><button class="boton b-primario">Abrir caja</button></div></form>`);
            $('#f-turno').addEventListener('submit', async (e) => {
                e.preventDefault();
                const r = await enviar(urls.abrirTurno, { monto_inicial: new FormData(e.target).get('monto') });
                if (r.ok) { raiz.dataset.turno = '1'; cerrarModal(); resolve(true); } else $('#error-turno').textContent = r.datos.causa;
            });
        });
    }

    function pedirReceta(controlado) { // P-29
        return new Promise((resolve) => {
            modal(`<form id="f-receta" class="p-6 space-y-4"><h3 class="text-2xl font-bold"><i class="fas fa-prescription text-amber-500"></i> Receta</h3>
                <div><label class="etiqueta">Médico</label><input name="medico" required class="campo"></div>
                <div><label class="etiqueta">N.º de receta</label><input name="numero" required class="campo"></div>
                ${controlado ? '<div><label class="etiqueta">CI del paciente (controlado)</label><input name="paciente_ci" required class="campo"></div>' : ''}
                <div class="flex gap-3 justify-end"><button type="button" class="cerrar boton b-gris">Cancelar</button><button class="boton b-primario">Continuar</button></div></form>`);
            $('#f-receta').addEventListener('submit', (e) => { e.preventDefault(); const f = new FormData(e.target); cerrarModal();
                resolve({ medico: f.get('medico'), numero: f.get('numero'), paciente_ci: f.get('paciente_ci') || '' }); });
            $('#modal-caja .cerrar').addEventListener('click', () => resolve(null));
        });
    }

    function pedirAutorizacion(causa) { // un cajero pide permiso: PIN de un administrador o su código temporal (D-23)
        return new Promise((resolve) => {
            modal(`<form id="f-autoriza" class="p-6 space-y-4"><h3 class="text-2xl font-bold"><i class="fas fa-key text-amber-500"></i> Autorización</h3>
                <p class="text-sm text-slate-600">${esc(causa)}</p>
                <p class="text-xs text-slate-500">Escribe el PIN del administrador o el código de 6 cifras que te mandó.</p>
                <input name="pin" type="password" inputmode="numeric" maxlength="6" autocomplete="off" required class="campo text-3xl text-center tracking-[0.4em] font-bold" placeholder="PIN o código">
                <div class="flex gap-3 justify-end"><button type="button" class="cerrar boton b-gris">Cancelar</button><button class="boton b-primario">Autorizar</button></div></form>`);
            $('#f-autoriza').addEventListener('submit', (e) => { e.preventDefault(); const pin = new FormData(e.target).get('pin'); cerrarModal(); resolve(pin); });
            $('#modal-caja .cerrar').addEventListener('click', () => resolve(null));
        });
    }

    async function enviar(url, cuerpo) {
        try {
            const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf, Accept: 'application/json' }, body: JSON.stringify(cuerpo) });
            const datos = await r.json().catch(() => ({ causa: 'Respuesta inesperada del servidor.' }));
            return { ok: r.ok, status: r.status, datos };
        } catch { return { ok: false, status: 0, datos: { causa: 'Sin conexión con el servidor. Revisa internet y vuelve a intentar: el carrito no se pierde.' } }; }
    }

    // ---- Cobrar ----
    async function cobrar(pinAutoriza = null, recetaPrevia = null) {
        if (ocupado) return; // evita cobrar dos veces con doble clic
        if (!estado.carrito.length) return alert('Agrega al menos un producto antes de cobrar.');
        if (!raiz.dataset.turno && !(await pedirTurno())) return;
        let receta = recetaPrevia;
        if (!receta && estado.carrito.some((l) => l.receta || l.controlado)) {
            receta = await pedirReceta(estado.carrito.some((l) => l.controlado));
            if (!receta) return;
        }
        const t = total();
        const pagos = estado.metodo === 'Mixto' ? Object.entries(estado.mixto).filter(([, v]) => Number(v) > 0).map(([metodo, monto]) => ({ metodo, monto }))
                                                 : [{ metodo: estado.metodo, monto: dinero(t) }];
        ocupado = true; $('#cobrar').disabled = true;
        const r = await enviar(urls.cobrar, {
            lineas: estado.carrito.map((l) => ({ producto_id: l.producto_id, nombre: l.nombre, cantidad: l.cantidad, precio: l.precio, medico_id: l.medico_id || null })),
            cliente_nombre: estado.cliente.nombre, cliente_nit: estado.cliente.nit, documento: estado.documento, pagos,
            recibido: estado.metodo === 'Efectivo' ? estado.recibido : (estado.metodo === 'Mixto' ? estado.mixto.Efectivo : ''),
            descuento: estado.descuento || 0, descuento_motivo: estado.motivo, receta, pin_autoriza: pinAutoriza,
        });
        ocupado = false; $('#cobrar').disabled = false;
        if (r.ok) {
            const doc = estado.documento;
            estado = { ...vacio(), documento: doc }; guardar();
            location.href = r.datos.ticket;
        } else if (r.datos.autorizacion) {
            const pin = await pedirAutorizacion(r.datos.causa);
            if (pin) cobrar(pin, receta);
        } else if (r.datos.causa && r.datos.causa.includes('caja está cerrada')) {
            raiz.dataset.turno = ''; if (await pedirTurno()) cobrar();
        } else alert(r.datos.causa || 'No se pudo cobrar.');
    }
    $('#cobrar').addEventListener('click', () => cobrar());

    // ---- Atajos de teclado (P-24) ----
    document.addEventListener('keydown', (e) => {
        if (e.key === 'F2') { e.preventDefault(); $('#buscar').focus(); $('#buscar').select(); }
        else if (e.key === 'F4') { e.preventDefault(); cobrar(); }
        else if (e.key === 'F8') { e.preventDefault(); otroServicio(); }
        else if (e.key === 'Escape') {
            if (!$('#modal').classList.contains('hidden')) cerrarModal();
            else { $('#buscar').value = ''; buscar(); $('#buscar').focus(); }
        }
    });

    pintar();
    buscar();
    if (!raiz.dataset.turno) pedirTurno();
})();
