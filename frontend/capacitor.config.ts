import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
	appId: 'co.growapp.movil',
	appName: 'GrowApp',
	webDir: 'build',
	server: {
		// En desarrollo la app se sirve por http (la API local es http y el
		// WebView bloquearia el mixed content con https).
		// En produccion debe usarse 'https' con la API servida por HTTPS.
		androidScheme: 'http'
	}
};

export default config;
