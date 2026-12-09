import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

const API_TARGET = process.env.VITE_API_TARGET || 'http://localhost:8000';
const EXPRESS_TARGET = process.env.VITE_EXPRESS_TARGET || 'http://localhost:3000';

// Servidores publicados que usa la app movil (`npm run build:movil`).
// Una variable de entorno VITE_API_URL / VITE_EXPRESS_URL los reemplaza.
const SERVIDORES_MOVIL = {
	VITE_API_URL: 'https://apigrowapp.onrender.com',
	VITE_EXPRESS_URL: 'https://apigrowappexpress.onrender.com'
};

// Reporte de Power BI incrustado en la pagina /tablero.
// La variable de entorno VITE_POWERBI_EMBED_URL lo reemplaza.
const POWERBI_EMBED_URL =
	'https://app.powerbi.com/reportEmbed?reportId=779a916a-f337-4a02-a6bb-0e7ed0f17f41&autoAuth=true&ctid=1e9aabe8-67f8-4f1c-a329-a754e92499ae';

export default defineConfig(({ mode }) => {
	process.env.VITE_POWERBI_EMBED_URL ??= POWERBI_EMBED_URL;

	if (mode === 'movil') {
		for (const [clave, valor] of Object.entries(SERVIDORES_MOVIL)) {
			process.env[clave] ??= valor;
		}
	}

	return {
		plugins: [sveltekit()],
		server: {
			proxy: {
				'/api-express': {
					target: EXPRESS_TARGET,
					changeOrigin: true,
					rewrite: (path) => path.replace(/^\/api-express/, '')
				},
				'/api': {
					target: API_TARGET,
					changeOrigin: true,
					rewrite: (path) => path.replace(/^\/api/, '')
				}
			}
		}
	};
});
