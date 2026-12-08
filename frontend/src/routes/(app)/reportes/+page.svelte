<script>
	import { onMount } from 'svelte';
	import { reportes } from '#lib/services/index.js';
	import { guardarYAbrir } from '#lib/services/archivos.js';
	import { exito, fallo } from '#lib/stores/toast.svelte.js';
	import PageHeader from '#lib/components/PageHeader/PageHeader.svelte';
	import AlertBox from '#lib/components/AlertBox/AlertBox.svelte';
	import LoadingSpinner from '#lib/components/LoadingSpinner/LoadingSpinner.svelte';

	// Rango por defecto visible en pantalla: ultimos 90 dias (igual que la API).
	const DIAS_POR_DEFECTO = 90;
	function isoLocal(fecha) {
		const m = String(fecha.getMonth() + 1).padStart(2, '0');
		const d = String(fecha.getDate()).padStart(2, '0');
		return `${fecha.getFullYear()}-${m}-${d}`;
	}
	function rangoPorDefecto() {
		const hasta = new Date();
		const desde = new Date(hasta);
		desde.setDate(desde.getDate() - DIAS_POR_DEFECTO);
		return { desde: isoLocal(desde), hasta: isoLocal(hasta) };
	}
	const rangoInicial = rangoPorDefecto();

	let tipo = $state('lecturas');
	let fechaDesde = $state(rangoInicial.desde);
	let fechaHasta = $state(rangoInicial.hasta);
	let invernaderoId = $state('');
	let tipoSensor = $state('');
	let estadoAlerta = $state('');
	let prioridad = $state('');
	let limite = $state(25);
	let offset = $state(0);

	let opciones = $state({ invernaderos: [], tipos_sensor: [], estados_alerta: [], prioridades: [], cultivos: [] });
	let resultado = $state({ total: 0, columnas: [], filas: [] });
	let cargando = $state(false);
	let error = $state('');
	let destinatario = $state('');
	let enviando = $state(false);

	const pagina = $derived(Math.floor(offset / limite) + 1);
	const paginas = $derived(Math.max(1, Math.ceil(resultado.total / limite)));

	function criterios() {
		return {
			tipo,
			fecha_desde: fechaDesde,
			fecha_hasta: fechaHasta,
			invernadero_id: invernaderoId,
			tipo_sensor: tipoSensor,
			estado_alerta: estadoAlerta,
			prioridad
		};
	}

	// Una busqueda nueva vuelve a la primera pagina; al paginar se conserva el offset.
	async function buscar(reiniciar = true) {
		cargando = true;
		error = '';
		if (reiniciar) offset = 0;
		try {
			resultado = await reportes.buscar({ ...criterios(), limite, offset });
		} catch (e) {
			error = e.message;
			resultado = { total: 0, columnas: [], filas: [] };
		} finally {
			cargando = false;
		}
	}

	async function cambiarPagina(nueva) {
		const nuevaOffset = (nueva - 1) * limite;
		if (nuevaOffset < 0 || nueva > paginas) return;
		offset = nuevaOffset;
		await buscar(false);
	}

	function limpiar() {
		const rango = rangoPorDefecto();
		tipo = 'lecturas';
		fechaDesde = rango.desde;
		fechaHasta = rango.hasta;
		invernaderoId = '';
		tipoSensor = '';
		estadoAlerta = '';
		prioridad = '';
		limite = 25;
		offset = 0;
		resultado = { total: 0, columnas: [], filas: [] };
		error = '';
	}

	async function descargar(formato) {
		error = '';
		try {
			const { blob, nombre } = await reportes.exportar(criterios(), formato);
			const accion = await guardarYAbrir(blob, nombre);
			exito(
				accion === 'descargado'
					? `Reporte ${formato.toUpperCase()} descargado.`
					: `Reporte ${formato.toUpperCase()} guardado en el dispositivo (${nombre}).`
			);
		} catch (e) {
			error = e.message;
		}
	}

	async function enviar() {
		error = '';
		if (!destinatario.trim()) {
			error = 'Indica el correo del destinatario.';
			return;
		}
		enviando = true;
		try {
			const respuesta = await reportes.enviar(criterios(), destinatario.trim(), ['pdf', 'xlsx']);
			exito(respuesta?.mensaje ?? 'Reporte enviado.');
			destinatario = '';
		} catch (e) {
			error = e.message;
		} finally {
			enviando = false;
		}
	}

	onMount(async () => {
		try {
			opciones = await reportes.opciones();
		} catch {
			opciones = { invernaderos: [], tipos_sensor: [], estados_alerta: [], prioridades: [], cultivos: [] };
		}
		await buscar();
	});
</script>

<PageHeader titulo="Reportes" icono="bi-file-earmark-text" subtitulo="Busqueda por criterios, exportacion y envio por correo">
	<button class="btn btn-outline-secondary btn-sm" type="button" onclick={limpiar}>
		<i class="bi bi-arrow-counterclockwise me-1"></i>Limpiar
	</button>
</PageHeader>

<div class="card mb-3">
	<div class="card-body">
		<div class="row g-3">
			<div class="col-12 col-md-3">
				<label class="form-label" for="tipo">Tipo de reporte</label>
				<select id="tipo" class="form-select" bind:value={tipo} onchange={() => (offset = 0)}>
					<option value="lecturas">Lecturas de sensores</option>
					<option value="alertas">Alertas</option>
				</select>
			</div>
			<div class="col-12 col-md-3">
				<label class="form-label" for="fecha_desde">Fecha inicial</label>
				<input id="fecha_desde" type="date" class="form-control" bind:value={fechaDesde} />
			</div>
			<div class="col-12 col-md-3">
				<label class="form-label" for="fecha_hasta">Fecha final</label>
				<input id="fecha_hasta" type="date" class="form-control" bind:value={fechaHasta} />
			</div>
			<div class="col-12 col-md-3">
				<label class="form-label" for="invernadero">Invernadero</label>
				<select id="invernadero" class="form-select" bind:value={invernaderoId}>
					<option value="">Todos</option>
					{#each opciones.invernaderos as item (item.id)}
						<option value={String(item.id)}>{item.nombre}</option>
					{/each}
				</select>
			</div>

			{#if tipo === 'lecturas'}
				<div class="col-12 col-md-3">
					<label class="form-label" for="tipo_sensor">Tipo de sensor</label>
					<select id="tipo_sensor" class="form-select" bind:value={tipoSensor}>
						<option value="">Todos</option>
						{#each opciones.tipos_sensor as item (item)}
							<option value={item}>{item}</option>
						{/each}
					</select>
				</div>
			{:else}
				<div class="col-12 col-md-3">
					<label class="form-label" for="estado_alerta">Estado de la alerta</label>
					<select id="estado_alerta" class="form-select" bind:value={estadoAlerta}>
						<option value="">Todos</option>
						{#each opciones.estados_alerta as item (item)}
							<option value={item}>{item}</option>
						{/each}
					</select>
				</div>
				<div class="col-12 col-md-3">
					<label class="form-label" for="prioridad">Prioridad</label>
					<select id="prioridad" class="form-select" bind:value={prioridad}>
						<option value="">Todas</option>
						{#each opciones.prioridades as item (item)}
							<option value={item}>{item}</option>
						{/each}
					</select>
				</div>
			{/if}

			<div class="col-12 col-md-3">
				<label class="form-label" for="limite">Filas por pagina</label>
				<select id="limite" class="form-select" bind:value={limite} onchange={() => (offset = 0)}>
					<option value={25}>25</option>
					<option value={50}>50</option>
					<option value={100}>100</option>
				</select>
			</div>
		</div>

		<div class="d-flex flex-wrap gap-2 mt-3">
			<button class="btn btn-success" type="button" onclick={() => buscar()} disabled={cargando}>
				<i class="bi bi-search me-1"></i>Buscar
			</button>
			<button class="btn btn-outline-success" type="button" onclick={() => descargar('pdf')} disabled={cargando}>
				<i class="bi bi-file-earmark-pdf me-1"></i>Descargar PDF
			</button>
			<button class="btn btn-outline-success" type="button" onclick={() => descargar('xlsx')} disabled={cargando}>
				<i class="bi bi-file-earmark-excel me-1"></i>Descargar Excel
			</button>
		</div>
	</div>
</div>

{#if error}
	<div class="mb-3">
		<AlertBox tipo="danger">{error}</AlertBox>
	</div>
{/if}

<div class="card">
	<div class="card-header bg-white d-flex flex-wrap justify-content-between align-items-center gap-2">
		<span class="fw-semibold">
			<i class="bi bi-table me-1"></i>Resultados
			{#if resultado.total > 0}
				<span class="text-muted small">({resultado.total} registros)</span>
			{/if}
		</span>
		<div class="d-flex align-items-center gap-2">
			<label class="form-label mb-0 small" for="destinatario">Enviar por correo a</label>
			<input
				id="destinatario"
				type="email"
				class="form-control form-control-sm"
				style="width: 240px"
				placeholder="control@ejemplo.com"
				bind:value={destinatario}
			/>
			<button class="btn btn-sm btn-primary" type="button" onclick={enviar} disabled={enviando || cargando}>
				<i class="bi bi-envelope me-1"></i>Enviar
			</button>
		</div>
	</div>

	<div class="card-body">
		{#if cargando}
			<LoadingSpinner />
		{:else if resultado.total === 0}
			<p class="text-muted mb-0">No hay datos para los criterios seleccionados.</p>
		{:else}
			<div class="table-responsive">
				<table class="table table-sm table-striped align-middle mb-0">
					<thead class="table-light">
						<tr>
							{#each resultado.columnas as columna (columna.clave)}
								<th scope="col">{columna.etiqueta}</th>
							{/each}
						</tr>
					</thead>
					<tbody>
						{#each resultado.filas as fila, indice (indice)}
							<tr>
								{#each resultado.columnas as columna (columna.clave)}
									<td>{fila[columna.clave] ?? ''}</td>
								{/each}
							</tr>
						{/each}
					</tbody>
				</table>
			</div>

			<div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mt-3">
				<span class="small text-muted">Pagina {pagina} de {paginas}</span>
				<div class="btn-group">
					<button class="btn btn-sm btn-outline-secondary" type="button" onclick={() => cambiarPagina(pagina - 1)} disabled={pagina <= 1}>
						<i class="bi bi-chevron-left" aria-hidden="true"></i>
						<span class="visually-hidden">Pagina anterior</span>
					</button>
					<button class="btn btn-sm btn-outline-secondary" type="button" onclick={() => cambiarPagina(pagina + 1)} disabled={pagina >= paginas}>
						<span class="visually-hidden">Pagina siguiente</span>
						<i class="bi bi-chevron-right" aria-hidden="true"></i>
					</button>
				</div>
			</div>
		{/if}
	</div>
</div>
