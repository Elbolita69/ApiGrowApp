import { Capacitor } from '@capacitor/core';
import { SecureStoragePlugin } from 'capacitor-secure-storage-plugin';

const KEY = 'growapp_token';

// En la app movil el token se guarda cifrado con el Android Keystore
// (SecureStoragePlugin); en el navegador se usa localStorage.
const esMovil = Capacitor.isNativePlatform();

async function leerToken() {
	if (esMovil) {
		try {
			const { value } = await SecureStoragePlugin.get({ key: KEY });
			if (value) return value;
		} catch {
		}
		return migrarTokenAntiguo();
	}
	try {
		return localStorage.getItem(KEY);
	} catch {
		return null;
	}
}

// Versiones anteriores del APK guardaban el token en localStorage:
// se mueve al almacenamiento seguro y se borra la copia en claro.
async function migrarTokenAntiguo() {
	let antiguo = null;
	try {
		antiguo = localStorage.getItem(KEY);
		localStorage.removeItem(KEY);
	} catch {
	}
	if (antiguo) await guardarToken(antiguo);
	return antiguo;
}

async function guardarToken(token) {
	if (esMovil) {
		try {
			await SecureStoragePlugin.set({ key: KEY, value: token });
		} catch {
		}
		return;
	}
	try {
		localStorage.setItem(KEY, token);
	} catch {
	}
}

async function borrarToken() {
	if (esMovil) {
		try {
			await SecureStoragePlugin.remove({ key: KEY });
		} catch {
		}
	}
	try {
		localStorage.removeItem(KEY);
	} catch {
	}
}

function decodificar(token) {
	try {
		const payload = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
		return JSON.parse(decodeURIComponent(escape(atob(payload))));
	} catch {
		return null;
	}
}

export const session = $state({
	token: null,
	userId: null,
	username: '',
	rol: '',
	nombre: '',
	modulos: [],
	listo: false
});

function aplicarToken(token) {
	const data = decodificar(token);
	session.token = token;
	session.userId = data ? Number(data.sub) : null;
	session.username = data?.username ?? '';
	session.rol = data?.rol ?? '';
}

export async function iniciarSesion(token) {
	aplicarToken(token);
	await guardarToken(token);
}

export async function restaurarSesion() {
	const token = await leerToken();
	if (token) aplicarToken(token);
	return !!token;
}

export function cerrarSesion() {
	session.token = null;
	session.userId = null;
	session.username = '';
	session.rol = '';
	session.nombre = '';
	session.modulos = [];
	session.listo = false;
	borrarToken();
}

export function permisosDe(nombreModulo) {
	return session.modulos.find((m) => m.nombre === nombreModulo) ?? null;
}
