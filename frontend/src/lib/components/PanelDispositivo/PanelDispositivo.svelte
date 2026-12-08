<script>
	import { onMount, onDestroy } from 'svelte';
	import { greenhouses, dispositivos } from '#lib/services/index.js';
	import { permisosDe } from '#lib/stores/session.svelte.js';
	import { exito, fallo } from '#lib/stores/toast.svelte.js';
	import { fechaHora, numero } from '#lib/utils/formato.js';

	// Panel de control del ESP32: muestra la ultima lectura de cada sensor del
	// invernadero y permite encender o apagar los actuadores. La orden se guarda
	// como "estado deseado"; el ESP32 la aplica en su siguiente consulta.
	const REFRESCO_MS = 10000;

	const ICONOS_SENSOR = {
		temperatura: 'bi-thermometer-half',
		humedad: 'bi-droplet-half',
		humedad_suelo: 'bi-moisture',
		luz: 'bi-brightness-high',
		ph: 'bi-eyedropper',
		co2: 'bi-cloud'
	};
	// Estado de cada sensor que calcula la API.
	const ESTADOS_SENSOR = {
		ok: { texto: 'OK', clase: 'success', icono: 'bi-check-circle' },
		sin_senal: { texto: 'Sin señal', clase: 'danger', icono: 'bi-plug' },
		sin_datos: { texto: 'Sin datos', clase: 'secondary', icono: 'bi-hourglass' },
		desactualizado: { texto: 'Sin lecturas recientes', clase: 'warning', icono: 'bi-clock-history' }
	};
	const AYUDA_SENSOR = {
		sin_senal: 'El ESP32 está conectado pero este sensor no responde: revisa sus cables.',
		sin_datos: 'Todavía no ha llegado ninguna lectura de este sensor.',
		desactualizado: 'Hace rato que no llega una lectura: ¿el ESP32 está encendido?'
	};

	const ICONOS_ACTUADOR = {
		bomba_agua: 'bi-water',
		luz_artificial: 'bi-lightbulb',
		ventilador: 'bi-fan',
		ventana: 'bi-window'
	};

	const permisos = permisosDe('actuators');
	const puedeControlar = !!permisos?.puede_editar;

	let invernaderos = $state([]);
	let greenhouseId = $state('');
	let datos = $state({ lecturas: [], sensores: [], actuadores: [] });
	// Si la API es anterior y no manda "sensores", se usan las lecturas.
	let sensores = $derived(datos.sensores ?? datos.lecturas.map((l) => ({ ...l, estado_sensor: 'ok' })));
	let cargando = $state(false);
	let enviando = $state(null);
	let error = $state('');
	let temporizador;

	async function cargar() {
		if (!greenhouseId) return;
		cargando = true;
		try {
			datos = await dispositivos.panel(greenhouseId);
			error = '';
		} catch (e) {
			error = e.message;
		} finally {
			cargando = false;
		}
	}

	async function cambiar(actuador) {
		const orden = actuador.estado_actuador === 'activo' ? 'apagar' : 'encender';
		enviando = actuador.id;
		try {
			const r = await dispositivos.accion(actuador.id, orden);
			(r?.en_linea === false ? fallo : exito)(r?.mensaje ?? `Orden enviada: ${orden}.`);
			await cargar();
		} catch (e) {
			fallo(e.message);
		} finally {
			enviando = null;
		}
	}

	function seleccionar() {
		try {
			localStorage.setItem('growapp_panel_invernadero', greenhouseId);
		} catch {
		}
		cargar();
	}

	onMount(async () => {
		try {
			invernaderos = await greenhouses.listar();
		} catch {
			invernaderos = [];
		}
		let guardado = '';
		try {
			guardado = localStorage.getItem('growapp_panel_invernadero') ?? '';
		} catch {
		}
		// Si hay un ESP32 en linea, se abre su invernadero; si no, el ultimo elegido.
		let conectado = '';
		try {
			const r = await dispositivos.conectados();
			const id = (r?.greenhouse_ids ?? []).map(String).find((i) => invernaderos.some((g) => String(g.id) === i));
			conectado = id ?? '';
		} catch {
		}
		const existe = invernaderos.some((g) => String(g.id) === guardado);
		greenhouseId = conectado || (existe ? guardado : invernaderos[0] ? String(invernaderos[0].id) : '');
		await cargar();
		temporizador = setInterval(cargar, REFRESCO_MS);
	});

	onDestroy(() => clearInterval(temporizador));
</script>

<div class="card mb-4 border-success-subtle">
	<div class="card-header bg-success-subtle d-flex flex-wrap align-items-center gap-2">
		<i class="bi bi-cpu text-success"></i>
		<strong>Panel de control (ESP32)</strong>
		{#if datos.dispositivo}
			{#if datos.dispositivo.en_linea}
				<span class="badge text-bg-success"><i class="bi bi-wifi me-1"></i>ESP32 en linea</span>
			{:else}
				<span class="badge text-bg-danger" title={datos.dispositivo.ultimo_contacto ? `Ultimo contacto: ${fechaHora(datos.dispositivo.ultimo_contacto)}` : 'Sin contacto desde que se inicio la API'}>
					<i class="bi bi-wifi-off me-1"></i>ESP32 desconectado
				</span>
			{/if}
		{/if}
		<span class="text-muted small d-none d-md-inline">se actualiza cada 10 s</span>
		<div class="ms-auto d-flex align-items-center gap-2">
			<label class="small text-muted" for="panel_invernadero">Invernadero</label>
			<select id="panel_invernadero" class="form-select form-select-sm" style="min-width: 220px" bind:value={greenhouseId} onchange={seleccionar}>
				{#each invernaderos as g (g.id)}
					<option value={String(g.id)}>{g.nombre}</option>
				{/each}
			</select>
		</div>
	</div>
	<div class="card-body">
		{#if error}
			<div class="alert alert-danger py-2 small">{error}</div>
		{/if}

		<h6 class="text-muted text-uppercase small mb-2">Sensores</h6>
		{#if sensores.length === 0}
			<p class="text-muted small">{cargando ? 'Cargando...' : 'Este invernadero no tiene sensores registrados.'}</p>
		{:else}
			<div class="row g-2 mb-3">
				{#each sensores as l (l.sensor_id)}
					{@const est = ESTADOS_SENSOR[l.estado_sensor] ?? ESTADOS_SENSOR.ok}
					<div class="col-6 col-lg-3">
						<div class="border rounded p-2 h-100 {l.estado_sensor === 'sin_senal' ? 'border-danger-subtle' : ''}">
							<div class="small text-muted text-truncate" title={l.nombre}>
								<i class="bi {ICONOS_SENSOR[l.tipo] ?? 'bi-activity'} me-1"></i>{l.nombre}
							</div>
							{#if l.valor !== null && l.valor !== undefined && l.estado_sensor !== 'sin_senal'}
								<div class="fs-4 fw-semibold">{numero(l.valor)} <span class="fs-6 text-muted">{l.unidad}</span></div>
							{:else}
								<div class="fs-4 fw-semibold text-muted">--</div>
							{/if}
							<span class="badge text-bg-{est.clase}" title={AYUDA_SENSOR[l.estado_sensor] ?? ''}>
								<i class="bi {est.icono} me-1"></i>{est.texto}
							</span>
							{#if l.timestamp}
								<div class="small text-muted mt-1">Última: {fechaHora(l.timestamp)}</div>
							{/if}
						</div>
					</div>
				{/each}
			</div>
		{/if}

		<h6 class="text-muted text-uppercase small mb-2">Actuadores</h6>
		{#if datos.actuadores.length === 0}
			<p class="text-muted small mb-0">Este invernadero no tiene actuadores registrados.</p>
		{:else}
			<div class="row g-2">
				{#each datos.actuadores as a (a.id)}
					{@const encendido = a.estado_actuador === 'activo'}
					<div class="col-12 col-md-6 col-lg-4">
						<div class="border rounded p-2 d-flex align-items-center gap-2 h-100">
							<i class="bi {ICONOS_ACTUADOR[a.tipo] ?? 'bi-toggle-on'} fs-3 {encendido ? 'text-success' : 'text-secondary'}"></i>
							<div class="flex-grow-1 min-w-0">
								<div class="fw-semibold text-truncate">{a.nombre}</div>
								<span class="badge text-bg-{encendido ? 'success' : 'secondary'}">{encendido ? 'Encendido' : 'Apagado'}</span>
							</div>
							{#if puedeControlar}
								<button
									type="button"
									class="btn btn-sm {encendido ? 'btn-outline-danger' : 'btn-success'}"
									disabled={enviando === a.id}
									onclick={() => cambiar(a)}
								>
									{#if enviando === a.id}
										<span class="spinner-border spinner-border-sm"></span>
									{:else}
										<i class="bi bi-power me-1"></i>{encendido ? 'Apagar' : 'Encender'}
									{/if}
								</button>
							{/if}
						</div>
					</div>
				{/each}
			</div>
			{#if !puedeControlar}
				<p class="small text-muted mt-2 mb-0">Tu rol puede ver el estado, pero no encender ni apagar actuadores.</p>
			{/if}
		{/if}
	</div>
</div>
