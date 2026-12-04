<script>
	import { goto } from '$app/navigation';
	import { onMount } from 'svelte';
	import { Capacitor } from '@capacitor/core';
	import { login } from '#lib/services/auth.js';
	import { iniciarSesion, restaurarSesion } from '#lib/stores/session.svelte.js';
	import { CLAVE_API_BASE, CLAVE_EXPRESS_BASE, BASE_FASTAPI } from '#lib/config.js';
	import AlertBox from '#lib/components/AlertBox/AlertBox.svelte';

	let username = $state('');
	let password = $state('');
	let error = $state('');
	let cargando = $state(false);
	let despertando = $state(false);

	const esMovil = Capacitor.isNativePlatform();
	const urlConfigurada = BASE_FASTAPI.startsWith('http');
	let mostrarServidor = $state(!urlConfigurada);
	let apiBase = $state('');
	let expressBase = $state('');

	onMount(async () => {
		if (await restaurarSesion()) {
			goto('/inicio', { replaceState: true });
			return;
		}
		if (esMovil) {
			try {
				apiBase = localStorage.getItem(CLAVE_API_BASE) ?? '';
				expressBase = localStorage.getItem(CLAVE_EXPRESS_BASE) ?? '';
			} catch {
			}
		}
	});

	function guardarServidor() {
		try {
			localStorage.setItem(CLAVE_API_BASE, apiBase.trim());
			localStorage.setItem(CLAVE_EXPRESS_BASE, expressBase.trim());
		} catch {
		}
		location.reload();
	}

	async function entrar(e) {
		e.preventDefault();
		error = '';
		cargando = true;
		// El plan gratuito de Render apaga el servidor inactivo: el primer
		// ingreso puede tardar cerca de un minuto mientras se enciende.
		const aviso = setTimeout(() => (despertando = true), 5000);
		try {
			const r = await login(username, password);
			await iniciarSesion(r.access_token);
			await goto('/inicio');
		} catch (err) {
			error = err instanceof Error ? err.message : String(err);
			if (error.includes('No se pudo conectar')) mostrarServidor = true;
		} finally {
			clearTimeout(aviso);
			despertando = false;
			cargando = false;
		}
	}
</script>

<div class="login min-vh-100 d-flex align-items-center justify-content-center p-3">
	<div class="card shadow-lg" style="max-width: 420px; width: 100%">
		<div class="card-body p-4 p-md-5">
			<div class="text-center mb-4">
				<i class="bi bi-flower1 display-4" style="color: var(--grow-primary)"></i>
				<h1 class="h3 mt-2 mb-0" style="color: var(--grow-dark)">GrowApp</h1>
				<p class="text-muted small">Invernadero inteligente</p>
			</div>
			<form onsubmit={entrar}>
				<div class="mb-3">
					<label class="form-label" for="usuario">Usuario</label>
					<div class="input-group">
						<span class="input-group-text"><i class="bi bi-person"></i></span>
						<input id="usuario" class="form-control" bind:value={username} required autocomplete="username" />
					</div>
				</div>
				<div class="mb-3">
					<label class="form-label" for="clave">Contrasena</label>
					<div class="input-group">
						<span class="input-group-text"><i class="bi bi-lock"></i></span>
						<input id="clave" type="password" class="form-control" bind:value={password} required autocomplete="current-password" />
					</div>
				</div>
				{#if error}<AlertBox>{error}</AlertBox>{/if}
				{#if despertando}
					<p class="small text-muted mb-2">
						<i class="bi bi-hourglass-split me-1"></i>El servidor se esta activando, puede tardar hasta un minuto.
					</p>
				{/if}
				<button class="btn btn-primary w-100" disabled={cargando}>
					{#if cargando}<span class="spinner-border spinner-border-sm me-1"></span>{/if}Ingresar
				</button>
			</form>

			{#if esMovil && (mostrarServidor || !urlConfigurada)}
				<div class="mt-3">
					<button
						class="btn btn-link btn-sm text-decoration-none px-0"
						type="button"
						onclick={() => (mostrarServidor = !mostrarServidor)}
					>
						<i class="bi bi-gear me-1"></i>Configurar servidor
					</button>
					{#if mostrarServidor}
						<div class="border rounded p-2 mt-1 bg-light">
							<label class="form-label small" for="api_base">URL base de la API</label>
							<input
								id="api_base"
								type="url"
								class="form-control form-control-sm mb-2"
								placeholder="https://api.growapp.co"
								bind:value={apiBase}
							/>
							<label class="form-label small" for="express_base">URL base de la API auxiliar</label>
							<input
								id="express_base"
								type="url"
								class="form-control form-control-sm mb-2"
								placeholder="https://externos.growapp.co"
								bind:value={expressBase}
							/>
							<button class="btn btn-sm btn-primary w-100" type="button" onclick={guardarServidor}>
								Guardar y recargar
							</button>
						</div>
					{/if}
				</div>
			{/if}
		</div>
	</div>
</div>

<style>
	.login {
		background: linear-gradient(135deg, #1b5e20 0%, #43a047 55%, #aed581 100%);
	}
</style>
