import { Capacitor } from '@capacitor/core';
import { Filesystem, Directory } from '@capacitor/filesystem';
import { FileOpener } from '@capacitor-community/file-opener';
import { Share } from '@capacitor/share';

function aBase64(blob) {
	return new Promise((resolve, reject) => {
		const lector = new FileReader();
		lector.onload = () => resolve(String(lector.result).split(',')[1] ?? '');
		lector.onerror = () => reject(lector.error);
		lector.readAsDataURL(blob);
	});
}

function descargarEnNavegador(blob, nombre) {
	const url = URL.createObjectURL(blob);
	const enlace = document.createElement('a');
	enlace.href = url;
	enlace.download = nombre;
	document.body.appendChild(enlace);
	enlace.click();
	enlace.remove();
	URL.revokeObjectURL(url);
}

// En el navegador descarga el archivo. En la app movil el WebView no
// soporta descargas: el archivo se guarda en Documentos del dispositivo y se
// abre con la app instalada para ese tipo (visor de PDF, Excel, Sheets...).
// Si no hay ninguna, se ofrece compartirlo (Drive, correo, WhatsApp...).
export async function guardarYAbrir(blob, nombre) {
	if (!Capacitor.isNativePlatform()) {
		descargarEnNavegador(blob, nombre);
		return 'descargado';
	}

	const data = await aBase64(blob);
	let uri;
	try {
		({ uri } = await Filesystem.writeFile({ path: nombre, data, directory: Directory.Documents, recursive: true }));
	} catch {
		// Sin acceso a Documentos (versiones antiguas de Android sin permiso):
		// se usa la cache privada de la app, que no requiere permisos.
		({ uri } = await Filesystem.writeFile({ path: nombre, data, directory: Directory.Cache, recursive: true }));
	}

	try {
		await FileOpener.open({ filePath: uri, contentType: blob.type || undefined, openWithDefault: false });
		return 'abierto';
	} catch {
		await Share.share({ title: nombre, files: [uri] });
		return 'compartido';
	}
}
