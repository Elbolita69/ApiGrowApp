<script>
	import { permisosDe } from '#lib/stores/session.svelte.js';
	import { tablero } from '#lib/services/index.js';
	import PageHeader from '#lib/components/PageHeader/PageHeader.svelte';
	import AlertBox from '#lib/components/AlertBox/AlertBox.svelte';

	const url = tablero.urlEmbed();
	const permitido = permisosDe('tablero');
	const configurado = url.length > 0;
</script>

<PageHeader titulo="Tablero" icono="bi-graph-up" subtitulo="Indicadores y graficos del negocio (Power BI)">
	{#if configurado}
		<a class="btn btn-outline-secondary btn-sm" href={url} target="_blank" rel="noopener">
			<i class="bi bi-box-arrow-up-right me-1"></i>Abrir en una pestana nueva
		</a>
	{/if}
</PageHeader>

{#if !permitido}
	<AlertBox tipo="danger">
		Tu rol no tiene permiso para ver el tablero. Consulta con el administrador del sistema.
	</AlertBox>
{:else if !configurado}
	<AlertBox tipo="warning">
		Todavia no hay una URL de Power BI configurada. Define <code>VITE_POWERBI_EMBED_URL</code> en
		<code>frontend/.env</code> con la URL de incrustacion del reporte publicado y reinicia el servidor
		de desarrollo. Por defecto se usa el reporte de GrowApp ya publicado en Power BI Service.
	</AlertBox>
{:else}
	<div class="card">
		<div class="card-body p-1">
			<iframe
				src={url}
				title="Tablero de indicadores"
				class="border-0 w-100"
				style="height: calc(100vh - 220px); min-height: 520px"
				frameborder="0"
				allowfullscreen
			></iframe>
		</div>
	</div>
{/if}
