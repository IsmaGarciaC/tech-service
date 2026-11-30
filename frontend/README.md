# Frontend de TechService

Aplicación React con TypeScript y Vite para la interfaz del taller.

## Desarrollo

Con el backend disponible en `http://127.0.0.1:8000`:

```sh
npm install
npm run dev
```

El servidor de desarrollo reenvía `/api` al backend. Para usar otro origen, copia `.env.example` a `.env.local` y ajusta `VITE_API_BASE_URL`.

## Verificación

```sh
npm run lint
npm test
npm run build
```
